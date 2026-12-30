import sqlite3

from app import app


def test_chat_script_has_valid_newline_escape():
    response = app.test_client().get("/")
    page = response.get_data(as_text=True)

    assert response.status_code == 200
    assert "output.textContent=data.reply+(data.by?'\\n— '+data.by:'')" in page
    assert "output.textContent=data.reply+(data.by?'\n— '+data.by:'')" not in page


def test_redesigned_homepage_keeps_chat_and_navigation():
    page = app.test_client().get("/").get_data(as_text=True)

    assert 'id="chat-form"' in page
    assert 'id="chat-question"' in page
    assert 'href="/visit">Your visit</a>' in page
    assert 'href="/visit">See what a check-up is like</a>' in page
    assert 'href="/insights"' in page
    assert 'href="/dashboard"' in page
    assert 'id="complaint"' in page


def test_dashboard_has_clinic_navigation():
    response = app.test_client().get("/dashboard")
    page = response.get_data(as_text=True)

    assert response.status_code == 200
    assert 'class="clinic-nav"' in page
    assert 'href="/insights"' in page


def test_public_pages_have_skip_link_and_main_target():
    client = app.test_client()
    for path in ("/", "/visit", "/insights", "/dashboard"):
        response = client.get(path)
        page = response.get_data(as_text=True)

        assert response.status_code == 200
        assert 'class="skip-link" href="#main-content"' in page
        assert 'id="main-content"' in page


def test_homepage_has_large_clear_chat_actions():
    page = app.test_client().get("/").get_data(as_text=True)

    assert 'Tap a question to start' in page
    assert 'What does cleaning cost?' in page
    assert '<span>Send</span>' in page
    assert '.quick-prompts button{min-height:52px' in page
    assert '.send-button{display:flex;flex:0 0 auto;min-width:100px;min-height:56px' in page


def test_homepage_smiling_mascot_is_decorative_and_motion_sensitive():
    page = app.test_client().get("/").get_data(as_text=True)

    assert 'class="smile-mascot" aria-hidden="true"' in page
    assert "@keyframes smile-grow" in page
    assert "@media(prefers-reduced-motion:reduce){.smile-mascot,.smile-mouth{animation:none!important}}" in page


def test_visit_page_has_illustrated_accessible_checkup_steps():
    page = app.test_client().get("/visit").get_data(as_text=True)

    assert "<title>Your check-up | Smile Nest Dental</title>" in page
    assert 'role="img" aria-labelledby="visit-scene-title visit-scene-desc"' in page
    assert "<ol class=\"visit-step-grid\">" in page
    assert "Say hello and chat" in page
    assert "Have a gentle look" in page
    assert "Talk about next steps" in page
    assert "Feeling nervous is okay." in page
    assert "@media(prefers-reduced-motion:reduce){.visit-scene-tooth{animation:none!important}}" in page


def test_analytics_dashboard_does_not_mix_in_patient_guide():
    page = app.test_client().get("/dashboard").get_data(as_text=True)

    assert "Who misses appointments?" in page
    assert "What happens at a check-up?" not in page
    assert 'href="/visit">Your visit</a>' in page


def test_complaint_database_path_can_use_persistent_volume(tmp_path, monkeypatch):
    database_path = tmp_path / "persistent" / "inbox.db"
    monkeypatch.setenv("INBOX_DB_PATH", str(database_path))

    response = app.test_client().post(
        "/complaint",
        data={"name": "Demo", "phone": "000", "message": "Test message"},
    )

    assert response.status_code == 200
    with sqlite3.connect(database_path) as connection:
        row = connection.execute("select name, phone, message from inbox").fetchone()
    assert row == ("Demo", "000", "Test message")
