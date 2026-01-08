from playwright.sync_api import sync_playwright
import time
import json

START_URL = "https://banner.udayton.edu/StudentRegistrationSsb/ssb/term/termSelection?mode=search"


def scrape_metadata(page):
    """Scrape the Class Details tab."""

    metadata_section = page.locator(
        "#classDetailsContentDetailsDiv section[aria-labelledby='classDetails']"
    )
    data = {}
    try:
        data["associated_term"] = metadata_section.locator(
            "span.status-bold:has-text('Associated Term:')"
        ).evaluate("el => el.nextSibling.textContent.trim()")
    except:
        data["associated_term"] = ""
    try:
        data["crn"] = (
            metadata_section.locator("#courseReferenceNumber").inner_text().strip()
        )
    except:
        data["crn"] = ""
    try:
        data["campus"] = metadata_section.locator(
            "span.status-bold:has-text('Campus:')"
        ).evaluate("el => el.nextSibling.textContent.trim()")
    except:
        data["campus"] = ""
    try:
        data["schedule_type"] = metadata_section.locator(
            "span.status-bold:has-text('Schedule Type:')"
        ).evaluate("el => el.nextSibling.textContent.trim()")
    except:
        data["schedule_type"] = ""
    try:
        data["section_number"] = (
            metadata_section.locator("#sectionNumber").inner_text().strip()
        )
    except:
        data["section_number"] = ""
    try:
        data["subject"] = metadata_section.locator("#subject").inner_text().strip()
    except:
        data["subject"] = ""
    try:
        data["course_number"] = (
            metadata_section.locator("#courseDisplay").inner_text().strip()
        )
    except:
        data["course_number"] = ""
    try:
        data["title"] = metadata_section.locator("#courseTitle").inner_text().strip()
    except:
        data["title"] = ""
    try:
        data["credit_hours"] = metadata_section.locator(
            "span.status-bold:has-text('Credit Hours:')"
        ).evaluate("el => el.nextSibling.textContent.trim()")
    except:
        data["credit_hours"] = ""
    try:
        data["grade_mode"] = metadata_section.locator(
            "span.status-bold:has-text('Grade Mode:')"
        ).evaluate("el => el.nextSibling.textContent.trim()")
    except:
        data["grade_mode"] = ""
    return data


def scrape_description(page):
    """Click Course Description tab and scrape description."""
    try:
        page.locator("h3#courseDescription").click()
        page.wait_for_selector(
            "#classDetailsContentDetailsDiv section[aria-labelledby='courseDescription']"
        )
        desc_section = page.locator(
            "#classDetailsContentDetailsDiv section[aria-labelledby='courseDescription']"
        )

        return (
            desc_section.inner_text()
            .strip()
            .removeprefix("Section information text:\n")
        )
    except:
        return ""


def scrape_requirements(page, tab_id):
    """Scrape a table of prerequisites or corequisites given the tab ID."""
    results = []
    tab_locator = page.locator(f"h3#{tab_id}")
    if tab_locator.count() > 0:
        tab_locator.click()
        page.wait_for_selector(
            f"#classDetailsContentDetailsDiv section[aria-labelledby='{tab_id}']"
        )
        section = page.locator(
            f"#classDetailsContentDetailsDiv section[aria-labelledby='{tab_id}']"
        )
        rows = section.locator("table.basePreqTable tbody tr")
        for i in range(rows.count()):
            row = rows.nth(i)
            cells = row.locator("td")
            results.append(
                {
                    "subject": (
                        cells.nth(4).inner_text().strip()
                        if cells.nth(4).count() > 0
                        else ""
                    ),
                    "course_number": (
                        cells.nth(5).inner_text().strip()
                        if cells.nth(5).count() > 0
                        else ""
                    ),
                    "level": (
                        cells.nth(6).inner_text().strip()
                        if cells.nth(6).count() > 0
                        else ""
                    ),
                    "grade": (
                        cells.nth(7).inner_text().strip()
                        if cells.nth(7).count() > 0
                        else ""
                    ),
                }
            )
    return results


def scrape_course(page, row):
    """Scrape one course popup and return course data dict."""
    link = row.locator("a.section-details-link")
    if not link.is_visible():
        return None

    link.scroll_into_view_if_needed()
    link.click()
    page.wait_for_selector(".ui-dialog")
    time.sleep(0.2)  # small delay to ensure popup is ready

    course_data = scrape_metadata(page)
    course_data["description"] = scrape_description(page)
    course_data["prerequisites"] = scrape_requirements(page, "preReqs")
    course_data["corequisites"] = scrape_requirements(page, "coReqs")

    # Close popup
    close_btn = page.locator(
        "div.ui-dialog-buttonset button.primary-button.small-button", has_text="Close"
    )
    page.wait_for_selector("div.ui-dialog-buttonset button.primary-button.small-button")
    close_btn.first.click()
    time.sleep(0.3)

    return course_data


def scrape_banner(max_pages):
    all_courses = []
    page_count = 0

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(START_URL)

        # Term selection
        page.wait_for_selector(".select2-chosen")
        page.click(".select2-chosen")
        page.fill(".select2-input", "Spring 2026")
        page.locator("div.select2-result-label", has_text="Spring 2026").click()
        page.locator("button#term-go").click(force=True)

        # Click Search
        page.wait_for_selector("button#search-go")
        page.locator("button#search-go").click()
        time.sleep(5)  # wait for AJAX

        while page_count < max_pages:
            page_count += 1
            print(f"Scraping page {page_count}...")

            # Process each row
            rows = page.locator("tr[data-id]")
            for i in range(rows.count()):
                row = rows.nth(i)
                course = scrape_course(page, row)
                if course:
                    all_courses.append(course)
                    print(course)

            # Check for Next button
            next_button = page.query_selector("button.paging-control.next.enabled")
            if next_button:
                next_button.click()
            else:
                print("No more pages.")
                break

    return all_courses


if __name__ == "__main__":
    courses = scrape_banner(max_pages=3000)
    print(f"Total courses scraped: {len(courses)}")

    # Write to JSON
    with open("courses.json", "w", encoding="utf-8") as f:
        json.dump(courses, f, ensure_ascii=False, indent=4)

    print("Courses saved to courses.json")
