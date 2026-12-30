import assistant

class Ok:
    def raise_for_status(self): pass
    def json(self):
        return {
            "choices": [{"message": {"content": "hi"}}],
            "content": [{"text": "hi"}],
        }

def setup(monkeypatch):
    for v in ("GEMINI_API_KEY", "ANTHROPIC_API_KEY", "OPENAI_API_KEY", "GROQ_API_KEY", "OLLAMA_MODEL"):
        monkeypatch.delenv(v, raising=False)

def test_no_ai(monkeypatch):
    setup(monkeypatch)
    assert assistant.reply("cleaning?")[1] == "built-in answers"
    assert assistant.reply("My face is swollen")[1] == "safety rule"

def test_choice_and_failover(monkeypatch):
    setup(monkeypatch)
    monkeypatch.setenv("GEMINI_API_KEY", "a")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "b")
    monkeypatch.setattr(assistant.requests, "post", lambda url, **k: Ok())
    assert assistant.reply("hello", "claude")[1] == "claude"
    def post(url, **k):
        if "google" in url: raise OSError
        return Ok()
    monkeypatch.setattr(assistant.requests, "post", post)
    assert assistant.reply("hello")[1] == "claude"

def test_provider_failure_logs_error_detail(monkeypatch, capsys):
    setup(monkeypatch)
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")

    def fail(url, **kwargs):
        raise assistant.requests.HTTPError("403 Client Error: Forbidden")

    monkeypatch.setattr(assistant.requests, "post", fail)
    reply, source = assistant.reply("hello")
    assert reply == assistant._unknown_reply("hello")
    assert source == "built-in answers"
    assert "Thanks" in reply or "sorry" in reply or "good question" in reply
    assert "I don't know" not in reply
    assert "gemini failed: HTTPError 403 Client Error: Forbidden" in capsys.readouterr().out

def test_unanswered_questions_get_polite_varied_fallbacks(monkeypatch):
    setup(monkeypatch)
    first, source = assistant.reply("Could you share general information about oral hygiene?")
    second, _ = assistant.reply("Do you have educational material about tooth anatomy?")

    assert source == "built-in answers"
    assert first != second
    assert all("team" in answer for answer in (first, second))
    assert all("I don't know" not in answer for answer in (first, second))

def test_same_unanswered_question_gets_consistent_fallback(monkeypatch):
    setup(monkeypatch)
    question = "Could you explain an unfamiliar procedure?"

    assert assistant.reply(question)[0] == assistant.reply(question)[0]

def test_known_question_never_depends_on_ai(monkeypatch):
    setup(monkeypatch)
    monkeypatch.setenv("GEMINI_API_KEY", "a")
    def should_not_call(*args, **kwargs):
        raise AssertionError("known clinic facts should not call an AI provider")
    monkeypatch.setattr(assistant.requests, "post", should_not_call)
    assert assistant.reply("How much is cleaning?") == (
        "Routine dental cleaning (scaling & polishing) starts at ₹1,200 and takes about 30–45 minutes.",
        "built-in answers",
    )

def test_automatic_unknown_question_uses_gemini_first(monkeypatch):
    setup(monkeypatch)
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    called = []

    def post(url, **kwargs):
        called.append(url)
        return Ok()

    monkeypatch.setattr(assistant.requests, "post", post)

    assert assistant.reply("Tell me something about dental care", "auto") == (
        "hi",
        "gemini",
    )
    assert called[0].startswith("https://generativelanguage.googleapis.com/")

def test_faq_variations_and_safety_priority(monkeypatch):
    setup(monkeypatch)
    assert "₹4,500–₹7,000" in assistant.reply("Do I need RCT?")[0]
    assert "no real street address" in assistant.reply("Where are you located?")[0]
    assert "Walk-ins are welcome" in assistant.reply("Are you open Sunday?")[0]
    assert "same-day urgent visit" in assistant.reply("I have a broken tooth")[0]
    assert assistant.reply("My face is swollen")[1] == "safety rule"
    assert "preferred day and time" in assistant.reply("Can I book an appointment?")[0]

def test_address_question_does_not_return_hours(monkeypatch):
    setup(monkeypatch)
    answer, source = assistant.reply("What is your address?")
    assert source == "built-in answers"
    assert "Pune" in answer
    assert "street address" in answer
    assert "Monday" not in answer

def test_faq_handles_common_misspellings(monkeypatch):
    setup(monkeypatch)
    assert "₹1,200" in assistant.reply("How much is clening?")[0]
    assert "preferred day and time" in assistant.reply("Can I make an appoitment?")[0]
    assert assistant.reply("My face is sweling badly")[1] == "safety rule"

def test_common_questions_use_only_known_clinic_facts(monkeypatch):
    setup(monkeypatch)
    assert "Sunday, 10:00 AM to 1:00 PM" in assistant.reply("Are you open on Sunday?")[0]
    assert "₹300" in assistant.reply("How much is a checkup?")[0]
    assert "UPI, card and cash" in assistant.reply("Do you take cash?")[0]
    assert "home visits" in assistant.reply("Do you make home visits?")[0]
    assert "whether that service is available" in assistant.reply("Do you offer braces?")[0]
    assert "different causes" in assistant.reply("I have a toothache")[0]
