import uuid

from playwright.sync_api import expect

TITLE_INPUT = 'input[placeholder="Give your note a title"]'
SEARCH_INPUT = 'input[placeholder="Search by title or content…"]'


def register_via_ui(page, live_servers, e2e_user_emails, password="testpass123"):
    email = f"e2e-{uuid.uuid4().hex[:10]}@example.com"
    e2e_user_emails.append(email)
    page.goto(f"{live_servers['frontend']}/register")
    page.fill('input[type="email"]', email)
    page.fill('input[type="password"]', password)
    page.click('button[type="submit"]')
    page.wait_for_url(f"{live_servers['frontend']}/library")
    return email


def create_note(page, live_servers, title, content="", tags=None):
    page.click("text=Create Note")
    page.wait_for_url("**/documents/new")
    page.fill(TITLE_INPUT, title)
    if content:
        page.fill("textarea", content)
    for tag in tags or []:
        tag_input = page.get_by_placeholder("Add tags (press Enter)")
        tag_input.fill(tag)
        tag_input.press("Enter")
    page.click('button:has-text("Save")')
    page.wait_for_url(f"{live_servers['frontend']}/library")


def test_create_note(page, live_servers, e2e_user_emails):
    register_via_ui(page, live_servers, e2e_user_emails)

    create_note(page, live_servers, "My E2E note", content="Created via Playwright")

    expect(page.locator("text=My E2E note")).to_be_visible()


def test_view_note_card_shows_details(page, live_servers, e2e_user_emails):
    register_via_ui(page, live_servers, e2e_user_emails)

    create_note(page, live_servers, "Viewable note", content="Body text for viewing", tags=["worklog"])

    expect(page.locator("text=Viewable note")).to_be_visible()
    expect(page.locator("text=Note").first).to_be_visible()  # type indicator badge
    expect(page.locator("text=#worklog")).to_be_visible()  # tag pill
    # created-date footer is rendered for every card
    expect(page.locator(".text-xs.text-slate-400").first).to_be_visible()


def test_edit_note(page, live_servers, e2e_user_emails):
    register_via_ui(page, live_servers, e2e_user_emails)
    create_note(page, live_servers, "Original title")
    expect(page.locator("text=Original title")).to_be_visible()

    page.click("text=Original title")
    page.wait_for_url("**/edit")
    title_input = page.locator(TITLE_INPUT)
    title_input.fill("")
    title_input.fill("Updated title")
    page.click('button:has-text("Save")')
    page.wait_for_url(f"{live_servers['frontend']}/library")

    expect(page.locator("text=Updated title")).to_be_visible()
    expect(page.locator("text=Original title")).not_to_be_visible()


def test_delete_note(page, live_servers, e2e_user_emails):
    register_via_ui(page, live_servers, e2e_user_emails)
    create_note(page, live_servers, "Delete target")
    expect(page.locator("text=Delete target")).to_be_visible()

    page.locator('[aria-label="Delete"]').click()
    modal = page.locator("div.fixed")
    modal.get_by_role("button", name="Delete", exact=True).click()

    expect(page.locator("text=Delete target")).not_to_be_visible()


def test_search_note(page, live_servers, e2e_user_emails):
    register_via_ui(page, live_servers, e2e_user_emails)
    create_note(page, live_servers, "Quarterly roadmap", content="Q3 planning notes")
    create_note(page, live_servers, "Grocery list", content="milk and eggs")

    page.fill(SEARCH_INPUT, "roadmap")
    page.wait_for_timeout(700)  # debounce (350ms) + round trip

    expect(page.locator("text=Quarterly roadmap")).to_be_visible()
    expect(page.locator("text=Grocery list")).not_to_be_visible()


def test_unauthorized_access_protection(page, live_servers, e2e_user_emails):
    register_via_ui(page, live_servers, e2e_user_emails)
    create_note(page, live_servers, "Secret note A")

    edit_href = page.locator('a[href*="/documents/"]').first.get_attribute("href")
    doc_id = edit_href.split("/documents/")[1].split("/edit")[0]

    page.click("text=Log out")
    page.wait_for_url("**/login")
    register_via_ui(page, live_servers, e2e_user_emails)

    # A second, unrelated user's library never shows the first user's note.
    expect(page.locator("text=Secret note A")).not_to_be_visible()

    # Navigating straight to the first user's document by URL doesn't leak it.
    page.goto(f"{live_servers['frontend']}/documents/{doc_id}/edit")
    page.wait_for_load_state("networkidle")
    expect(page.locator(TITLE_INPUT)).to_have_value("")
