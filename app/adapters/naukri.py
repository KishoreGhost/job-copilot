import json
import time
import random
import logging
import os
from typing import List, Optional
from urllib.parse import quote_plus

from playwright.sync_api import sync_playwright, Page, Browser, BrowserContext

from app.adapters.base import JobPlatform, ScrapedJob

logger = logging.getLogger(__name__)

# Storage state file for session persistence
_STATE_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "data")
_STATE_FILE = os.path.join(_STATE_DIR, "naukri_state.json")


class NaukriAdapter(JobPlatform):
    """Playwright-based adapter for Naukri.com."""

    platform_name = "naukri"

    BASE_URL = "https://www.naukri.com"
    LOGIN_URL = "https://www.naukri.com/nlogin/login"
    PROFILE_URL = "https://www.naukri.com/mnjuser/profile"

    def __init__(self):
        self._playwright = None
        self._browser: Optional[Browser] = None
        self._context: Optional[BrowserContext] = None
        self._page: Optional[Page] = None
        self._logged_in = False

    # ── Browser Setup ──────────────────────────────────────────────

    def _init_browser(self, headless: bool = False):
        """Initialize Playwright Chromium browser."""
        self._playwright = sync_playwright().start()
        self._browser = self._playwright.chromium.launch(
            headless=headless,
            args=[
                "--no-sandbox",
                "--disable-dev-shm-usage",
                "--disable-blink-features=AutomationControlled",
            ],
        )
        self._context = self._browser.new_context(
            viewport={"width": 1920, "height": 1080},
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/145.0.0.0 Safari/537.36"
            ),
        )

        # Apply stealth patches
        try:
            from playwright_stealth import stealth_sync
            stealth_sync(self._context)
        except ImportError:
            logger.warning("playwright-stealth not installed, skipping stealth patches")

        self._page = self._context.new_page()

    def _random_delay(self, min_s: float = 1.0, max_s: float = 3.0):
        """Human-like random delay between actions."""
        time.sleep(random.uniform(min_s, max_s))

    def _type_human(self, locator, text: str):
        """Type text with human-like per-character delays."""
        for char in text:
            locator.press(char)
            time.sleep(random.uniform(0.05, 0.15))

    def _find_first(self, selectors: list[str]):
        """Return first visible locator matching any of the selectors."""
        for sel in selectors:
            loc = self._page.locator(sel)
            if loc.count() > 0 and loc.first.is_visible():
                return loc.first
        return None

    # ── Authentication ─────────────────────────────────────────────

    def login(self, username: str, password: str) -> bool:
        """Log into Naukri with email/password."""
        if self._page is None:
            self._init_browser(headless=False)

        try:
            logger.info("Navigating to Naukri login page...")
            self._page.goto(self.LOGIN_URL, wait_until="domcontentloaded")
            self._random_delay(2, 4)

            # Fill email
            email_field = self._find_first([
                "input[placeholder*='Email' i]",
                "input[type='email']",
                "input#usernameField",
            ])
            if not email_field:
                logger.error("Could not find email field")
                return False

            email_field.click()
            self._random_delay(0.3, 0.5)
            self._type_human(email_field, username)
            self._random_delay(0.5, 1.0)

            # Fill password
            pwd_field = self._find_first([
                "input[placeholder*='Password' i]",
                "input[type='password']",
                "input#passwordField",
            ])
            if not pwd_field:
                logger.error("Could not find password field")
                return False

            pwd_field.click()
            self._random_delay(0.3, 0.5)
            self._type_human(pwd_field, password)
            self._random_delay(0.5, 1.5)

            # Click login button
            login_btn = self._find_first([
                "button[type='submit']",
                "button.loginButton",
                "div.login-btn button",
            ])
            if login_btn:
                login_btn.click()
            self._random_delay(3, 5)

            # Check if OTP page appeared
            if self._check_otp_required():
                logger.warning(
                    "OTP verification required! Please enter OTP manually in the browser window."
                )
                self._wait_for_otp_completion(timeout=120)

            # Verify login success
            if self._verify_logged_in():
                self._logged_in = True
                logger.info("Successfully logged into Naukri!")
                return True

            logger.error("Login failed — could not verify logged-in state.")
            return False

        except Exception as e:
            logger.error(f"Login error: {e}")
            return False

    def _check_otp_required(self) -> bool:
        """Check if Naukri is showing an OTP verification page."""
        otp = self._find_first([
            "input[placeholder*='OTP' i]",
            "input.otp-input",
            "div.otp-container",
        ])
        return otp is not None

    def _wait_for_otp_completion(self, timeout: int = 120):
        """Wait for user to manually complete OTP verification."""
        start = time.time()
        while time.time() - start < timeout:
            if self._verify_logged_in():
                return
            time.sleep(2)
        raise TimeoutError("OTP verification timed out after 120 seconds.")

    def _verify_logged_in(self) -> bool:
        """Check if we're logged in by looking for profile/dashboard elements."""
        indicators = [
            ".nI-gNb-drawer__icon",
            ".nI-gNb-sb__icon",
            ".view-profile",
        ]
        for sel in indicators:
            if self._page.locator(sel).count() > 0:
                return True

        # Check URL — if redirected away from login page
        current_url = self._page.url.lower()
        if "nlogin" not in current_url and "naukri.com" in current_url:
            return True

        return False

    # ── Cookie Management ──────────────────────────────────────────

    def load_cookies(self, cookies_json: Optional[str]) -> bool:
        """Restore session from saved cookies."""
        if not cookies_json:
            return False

        if self._page is None:
            self._init_browser(headless=False)

        try:
            cookies = json.loads(cookies_json)
            self._context.add_cookies(cookies)

            self._page.goto(self.BASE_URL, wait_until="domcontentloaded")
            self._random_delay(2, 3)

            if self._verify_logged_in():
                self._logged_in = True
                logger.info("Session restored from cookies.")
                return True

            return False
        except Exception as e:
            logger.error(f"Cookie restore failed: {e}")
            return False

    def save_cookies(self) -> Optional[str]:
        """Save current session cookies as JSON."""
        if self._context is None:
            return None
        try:
            cookies = self._context.cookies()
            return json.dumps(cookies)
        except Exception:
            return None

    # ── Job Search ─────────────────────────────────────────────────

    def search_jobs(
        self,
        keywords: List[str],
        locations: List[str],
        experience_years: int = 0,
        pages: int = 3,
    ) -> List[ScrapedJob]:
        """Search Naukri for jobs matching filters."""
        if not self._logged_in:
            raise RuntimeError("Must login before searching.")

        all_jobs: List[ScrapedJob] = []
        keyword_str = "-".join(keywords) if keywords else "jobs"

        for page_num in range(1, pages + 1):
            try:
                url = self._build_search_url(keyword_str, locations, experience_years, page_num)
                logger.info(f"Scraping page {page_num}: {url}")
                self._page.goto(url, wait_until="domcontentloaded")
                self._random_delay(2, 4)

                # Wait for job cards to load
                card_sel = "div.srp-jobtuple-wrapper, article.jobTuple, div.cust-job-tuple"
                try:
                    self._page.wait_for_selector(card_sel, timeout=10000)
                except Exception:
                    logger.warning(f"No job cards found on page {page_num}.")
                    break

                jobs = self._parse_job_cards()
                if not jobs:
                    logger.info(f"No more jobs found on page {page_num}. Stopping.")
                    break

                all_jobs.extend(jobs)
                logger.info(f"Page {page_num}: found {len(jobs)} jobs (total: {len(all_jobs)})")
                self._random_delay(2, 5)

            except Exception as e:
                logger.error(f"Error scraping page {page_num}: {e}")
                continue

        return all_jobs

    def _build_search_url(
        self,
        keyword: str,
        locations: List[str],
        experience: int,
        page: int,
    ) -> str:
        """Build Naukri search URL with filters."""
        base = f"{self.BASE_URL}/{quote_plus(keyword)}-jobs"
        params = []

        if locations:
            params.append(f"l={quote_plus(','.join(locations))}")

        if experience > 0:
            params.append(f"experience={experience}")

        if page > 1:
            params.append(f"pageNo={page}")

        params.append("sortBy=date")

        url = base
        if params:
            url += "?" + "&".join(params)
        return url

    def _parse_job_cards(self) -> List[ScrapedJob]:
        """Parse job listing cards from the current search results page."""
        jobs = []

        card_selectors = [
            "div.srp-jobtuple-wrapper",
            "article.jobTuple",
            "div.cust-job-tuple",
            "div[data-job-id]",
        ]

        cards = []
        for selector in card_selectors:
            found = self._page.locator(selector)
            if found.count() > 0:
                cards = found.all()
                break

        for card in cards:
            try:
                job = self._extract_job_from_card(card)
                if job:
                    jobs.append(job)
            except Exception as e:
                logger.debug(f"Failed to parse a job card: {e}")
                continue

        return jobs

    def _extract_job_from_card(self, card) -> Optional[ScrapedJob]:
        """Extract job details from a single job card element."""
        title = ""
        company = ""
        location = ""
        salary = ""
        experience = ""
        job_url = ""
        job_id = ""

        # Title
        for sel in ["a.title", "a.jobTitle", "h2 a", "a[class*='title']"]:
            el = card.locator(sel)
            if el.count() > 0:
                title = el.first.inner_text().strip()
                job_url = el.first.get_attribute("href") or ""
                break

        if not title:
            return None

        # Company
        for sel in ["a.comp-name", "a.subTitle", "a[class*='comp']", "span.comp-name"]:
            el = card.locator(sel)
            if el.count() > 0:
                company = el.first.inner_text().strip()
                break

        # Experience
        for sel in ["span.exp", "span.expwdth", "li.experience span", "span[class*='exp']"]:
            el = card.locator(sel)
            if el.count() > 0:
                experience = el.first.inner_text().strip()
                break

        # Salary
        for sel in ["span.sal", "span.salwdth", "li.salary span", "span[class*='sal']"]:
            el = card.locator(sel)
            if el.count() > 0:
                salary = el.first.inner_text().strip()
                break

        # Location
        for sel in ["span.loc", "span.locwdth", "li.location span", "span[class*='loc']"]:
            el = card.locator(sel)
            if el.count() > 0:
                location = el.first.inner_text().strip()
                break

        # Job ID from data attribute or URL
        job_id = card.get_attribute("data-job-id") or ""
        if not job_id and job_url:
            parts = job_url.rstrip("/").split("-")
            for part in parts:
                if part.startswith("jid_"):
                    job_id = part
                    break
            if not job_id:
                job_id = job_url.rstrip("/").split("/")[-1]

        return ScrapedJob(
            external_job_id=job_id,
            platform="naukri",
            title=title,
            company=company,
            description="",
            location=location,
            salary=salary,
            experience_required=experience,
            job_url=job_url,
            job_type="direct_apply",
            posted_date="",
        )

    # ── Apply to Job ───────────────────────────────────────────────

    def apply_to_job(self, job: ScrapedJob, resume_path: str) -> bool:
        """Navigate to job page and click apply."""
        if not self._logged_in:
            raise RuntimeError("Must login before applying.")

        try:
            logger.info(f"Applying to: {job.title} at {job.company}")
            self._page.goto(job.job_url, wait_until="domcontentloaded")
            self._random_delay(2, 4)

            # Look for apply button
            apply_btn = self._find_first([
                "button#apply-button",
                "button.apply-button",
                "button[class*='apply']",
                "div.apply-button-container button",
                "button.styles_apply-button",
                "a.apply",
            ])
            if not apply_btn:
                logger.warning(f"No apply button found for job: {job.title}")
                return False

            # Check if it's an external apply (skip those)
            btn_text = apply_btn.inner_text().lower()
            if "company" in btn_text or "external" in btn_text:
                logger.info(f"Skipping external apply: {job.title}")
                return False

            # Click apply
            apply_btn.click(force=True)
            self._random_delay(2, 3)

            # Handle chatbot/questionnaire if present
            questionnaire = self._find_first([
                "div.chatbot-container",
                "div.questionnaire",
                "div[class*='chatbot']",
            ])
            if questionnaire:
                logger.warning(f"Job has questionnaire — skipping: {job.title}")
                return False

            # Check for resume upload option
            file_input = self._page.locator("input[type='file']")
            if file_input.count() > 0:
                file_input.first.set_input_files(resume_path)
                self._random_delay(1, 2)

            # Check for success indicators
            self._random_delay(2, 3)
            if self._check_apply_success():
                logger.info(f"Successfully applied to: {job.title}")
                return True

            logger.warning(f"Could not confirm application for: {job.title}")
            return False

        except Exception as e:
            logger.error(f"Error applying to {job.title}: {e}")
            return False

    def _check_apply_success(self) -> bool:
        """Check if application was submitted successfully."""
        success_indicators = [
            "successfully applied",
            "application submitted",
            "already applied",
            "applied successfully",
        ]

        page_text = self._page.content().lower()
        for indicator in success_indicators:
            if indicator in page_text:
                return True

        # Check for success modal/toast
        success_el = self._find_first([
            "div.success-message",
            "div[class*='success']",
            "div.applied-tag",
        ])
        return success_el is not None

    # ── Profile Setup (Auto-Onboard) ─────────────────────────────

    def setup_profile(self, resume_path: str, parsed_data: dict) -> dict[str, str]:
        """
        Auto-fill Naukri profile sections from parsed resume data.
        Returns dict mapping section names to 'success' or error message.
        """
        if not self._logged_in:
            raise RuntimeError("Must login before setting up profile.")

        results: dict[str, str] = {}

        # Step 1: Upload resume PDF
        results["resume_upload"] = self._setup_upload_resume(resume_path)

        # Step 2: Navigate to profile edit page
        try:
            self._page.goto(self.PROFILE_URL, wait_until="domcontentloaded")
            self._random_delay(2, 4)
        except Exception as e:
            results["navigation"] = f"Failed to load profile page: {e}"
            return results

        # Step 3: Fill resume headline
        results["headline"] = self._setup_fill_headline(parsed_data.get("headline", ""))

        # Step 4: Fill profile summary
        results["summary"] = self._setup_fill_summary(parsed_data.get("summary", ""))

        # Step 5: Fill key skills
        results["skills"] = self._setup_fill_skills(parsed_data.get("skills", []))

        # Step 6: Fill work experience
        results["experience"] = self._setup_fill_experience(parsed_data.get("experience", []))

        # Step 7: Fill education
        results["education"] = self._setup_fill_education(parsed_data.get("education", []))

        return results

    def _setup_upload_resume(self, resume_path: str) -> str:
        """Upload resume PDF to Naukri profile."""
        try:
            self._page.goto(self.PROFILE_URL, wait_until="domcontentloaded")
            self._random_delay(2, 3)

            file_input = self._page.locator("input[type='file']")
            if file_input.count() == 0:
                return "No file input found on profile page"

            file_input.first.set_input_files(resume_path)
            self._random_delay(3, 5)
            return "success"
        except Exception as e:
            return f"Upload failed: {e}"

    def _setup_fill_headline(self, headline: str) -> str:
        """Fill the resume headline field."""
        if not headline:
            return "skipped (no headline data)"
        try:
            self._click_edit_icon("resumeHeadline")
            self._random_delay(0.5, 1)

            field = self._find_editable_field("resumeHeadline")
            if not field:
                return "Could not find headline field"

            field.fill("")
            self._random_delay(0.3, 0.5)
            field.fill(headline)
            self._random_delay(0.5, 1)

            self._click_save_button()
            self._random_delay(1, 2)
            return "success"
        except Exception as e:
            return f"Failed: {e}"

    def _setup_fill_summary(self, summary: str) -> str:
        """Fill the profile summary section."""
        if not summary:
            return "skipped (no summary data)"
        try:
            self._click_edit_icon("profileSummary")
            self._random_delay(0.5, 1)

            field = self._find_editable_field("profileSummary")
            if not field:
                return "Could not find summary field"

            field.fill("")
            self._random_delay(0.3, 0.5)
            # Type summary in chunks with delays
            for chunk in [summary[i:i+20] for i in range(0, len(summary), 20)]:
                field.press_sequentially(chunk, delay=random.uniform(20, 80))
            self._random_delay(0.5, 1)

            self._click_save_button()
            self._random_delay(1, 2)
            return "success"
        except Exception as e:
            return f"Failed: {e}"

    def _setup_fill_skills(self, skills: list[str]) -> str:
        """Fill the key skills section."""
        if not skills:
            return "skipped (no skills data)"
        try:
            self._click_edit_icon("keySkills")
            self._random_delay(0.5, 1)

            skill_input = self._find_first([
                "input[placeholder*='skill' i]",
                "input[placeholder*='Skill' i]",
                "input.chipInput",
                "div.keySkills input",
                "input[class*='skill' i]",
            ])

            if not skill_input:
                return "Could not find skills input"

            for skill in skills[:20]:
                skill_input.fill(skill)
                self._random_delay(0.3, 0.6)
                skill_input.press("Enter")
                self._random_delay(0.2, 0.4)

            self._click_save_button()
            self._random_delay(1, 2)
            return "success"
        except Exception as e:
            return f"Failed: {e}"

    def _setup_fill_experience(self, experience: list[dict]) -> str:
        """Fill work experience entries."""
        if not experience:
            return "skipped (no experience data)"
        try:
            filled = 0
            for exp in experience[:5]:
                try:
                    add_btn = self._page.get_by_text("Add employment", exact=False)
                    if add_btn.count() > 0:
                        add_btn.first.click()
                        self._random_delay(1, 2)

                    self._fill_field_by_placeholder("company", exp.get("company", ""))
                    self._random_delay(0.3, 0.5)
                    self._fill_field_by_placeholder("designation", exp.get("title", ""))
                    self._random_delay(0.3, 0.5)

                    if exp.get("description"):
                        textarea = self._page.locator("textarea")
                        if textarea.count() > 0:
                            textarea.last.fill(exp["description"][:500])

                    self._click_save_button()
                    self._random_delay(1, 2)
                    filled += 1
                except Exception:
                    continue

            if filled == 0:
                return "Could not fill any experience entries"
            return "success"
        except Exception as e:
            return f"Failed: {e}"

    def _setup_fill_education(self, education: list[dict]) -> str:
        """Fill education entries."""
        if not education:
            return "skipped (no education data)"
        try:
            filled = 0
            for edu in education[:3]:
                try:
                    add_btn = self._page.get_by_text("Add education", exact=False)
                    if add_btn.count() > 0:
                        add_btn.first.click()
                        self._random_delay(1, 2)

                    self._fill_field_by_placeholder("education", edu.get("degree", ""))
                    self._fill_field_by_placeholder("course", edu.get("degree", ""))
                    self._random_delay(0.3, 0.5)
                    self._fill_field_by_placeholder("university", edu.get("institution", ""))
                    self._fill_field_by_placeholder("institute", edu.get("institution", ""))
                    self._random_delay(0.3, 0.5)

                    self._click_save_button()
                    self._random_delay(1, 2)
                    filled += 1
                except Exception:
                    continue

            if filled == 0:
                return "Could not fill any education entries"
            return "success"
        except Exception as e:
            return f"Failed: {e}"

    # ── Setup Helpers ─────────────────────────────────────────────

    def _click_edit_icon(self, section_id: str):
        """Click the edit/pencil icon for a profile section."""
        edit_selectors = [
            f"span[class*='edit'][class*='{section_id}']",
            f"div[id*='{section_id}'] span[class*='edit']",
            f"div[class*='{section_id}'] span[class*='edit']",
            f"div[id*='{section_id}'] .editIcon",
            f"div[class*='{section_id}'] .editIcon",
        ]
        for sel in edit_selectors:
            loc = self._page.locator(sel)
            if loc.count() > 0:
                loc.first.click()
                return

    def _find_editable_field(self, section_id: str):
        """Find the main editable field (textarea or input) in a section."""
        selectors = [
            f"div[id*='{section_id}'] textarea",
            f"div[class*='{section_id}'] textarea",
            f"div[id*='{section_id}'] input[type='text']",
            f"div[class*='{section_id}'] input[type='text']",
            "div.textEditor textarea",
            "textarea.textEditor",
            "form textarea",
        ]
        for sel in selectors:
            loc = self._page.locator(sel)
            if loc.count() > 0:
                return loc.first
        return None

    def _fill_field_by_placeholder(self, placeholder_hint: str, value: str):
        """Find an input by partial placeholder match and fill it."""
        if not value:
            return
        selectors = [
            f"input[placeholder*='{placeholder_hint}' i]",
            f"input[name*='{placeholder_hint}' i]",
            f"input[id*='{placeholder_hint}' i]",
        ]
        for sel in selectors:
            loc = self._page.locator(sel)
            if loc.count() > 0:
                loc.first.fill(value)
                return

    def _click_save_button(self):
        """Click the save/submit button in the current form."""
        save_selectors = [
            "button[type='submit']",
            "button.save",
            "button[class*='save' i]",
            "button[class*='Save' i]",
            "input[type='submit']",
        ]
        for sel in save_selectors:
            loc = self._page.locator(sel)
            if loc.count() > 0 and loc.first.is_visible():
                loc.first.click()
                return
        # Fallback: text-based
        save_btn = self._page.get_by_text("Save", exact=False)
        if save_btn.count() > 0:
            save_btn.first.click()

    # ── Cleanup ────────────────────────────────────────────────────

    def close(self):
        """Close the browser."""
        try:
            if self._context:
                self._context.close()
            if self._browser:
                self._browser.close()
            if self._playwright:
                self._playwright.stop()
        except Exception:
            pass
        self._page = None
        self._context = None
        self._browser = None
        self._playwright = None
        self._logged_in = False
