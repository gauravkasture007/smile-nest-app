# Smile Nest Dental demo

Smile Nest Dental is a friendly, accessible Flask demo for a dental clinic. It brings clinic information, common questions, a patient check-up guide, feedback, and appointment data insights together in one small app. Clinic contact and pricing details are illustrative demo content, not verified real-world information.

## What the project includes
- **An easy-to-use clinic homepage:** high-contrast colors, clear language, large touch targets, keyboard skip links, visible focus states, responsive layouts, and reduced-motion support.
- **A welcoming visual experience:** an animated smiling-tooth mascot and an illustrated `/visit` page that explains a common dental check-up in three simple steps, with reassuring guidance for nervous visitors.
- **A clinic chat assistant:** safety responses and typo-tolerant built-in FAQs take priority. Automatic provider selection tries Gemini first, then other configured providers; when no provider is available or a clinic-specific fact is unknown, the assistant responds politely without guessing.
- **Optional AI integrations:** Gemini, Anthropic, OpenAI, Groq, and Ollama can be configured through environment variables. The built-in FAQs work without an AI key.
- **Feedback and persistence:** a feedback form and optional password-protected `/inbox`; Docker stores submissions in a named volume so they survive container restarts.
- **Appointment insights:** `/dashboard` compares missed appointment rates and `/insights` summarizes patterns from a public, anonymized Brazilian dataset. These are not Smile Nest patient records, and observed links do not establish causes.
- **Containerized local run:** Docker Compose serves the app at `http://localhost:5002` and keeps the container's internal port at `5000`.

## Run on Windows (PowerShell, inside this folder)
    py -m pip install -r requirements.txt
    $env:ADMIN_PASSWORD="choose-a-long-password"
    py app.py
Open http://localhost:5000. No AI or key is needed.

## AI providers: set one or several before py app.py
    $env:GEMINI_API_KEY="..."        # free tier
    $env:ANTHROPIC_API_KEY="..."     # Claude, billed
    $env:OPENAI_API_KEY="..."; $env:OPENAI_MODEL="model-name"
    $env:GROQ_API_KEY="..."; $env:GROQ_MODEL="model-name"
    $env:OLLAMA_MODEL="model-name"   # local, no key
Safety rules and typo-tolerant built-in clinic FAQs are checked first, so known clinic facts never depend on an AI provider. For questions the FAQs cannot answer, Automatic tries Gemini first, then other configured providers; if none are configured or available, the assistant gives a polite, non-guessing response directing the visitor to the clinic team. You can also pick a provider in the chat.
Built-in FAQs cover clinic prices, hours, booking, payments and common service questions; typo-tolerant matching handles minor spelling mistakes. Answers about services not confirmed here direct users to the clinic team. FAQ topics were informed by the [ADA MouthHealthy topic index](https://www.mouthhealthy.org/all-topics-a-z); clinic details above are specific to this demo.

## Run with Docker
From this folder, configure the optional provider/admin environment values, then start with Compose:

    $env:GEMINI_API_KEY="..."   # optional; needed for Gemini answers beyond the FAQs
    $env:ADMIN_PASSWORD="choose-a-long-password"   # optional; protects /inbox
    docker compose up --build -d

Open http://localhost:5002. The `/visit` page is a patient-friendly check-up guide; `/dashboard` remains the appointment analytics dashboard. The named `smile-nest-data` volume preserves complaint submissions across container restarts. Stop the app with `docker compose down`; the named volume remains. For another AI provider, set its environment variable in PowerShell before starting Compose. Never put keys in the image or Dockerfile.

## Put it online (Render)
Upload to GitHub (never your key), create a free Web Service, build `pip install -r requirements.txt`,
start `gunicorn app:app`, and add the variables above in Render. Saved complaints vanish on restart. Demo data only.

## Real data: appointment no-shows
Download `KaggleV2-May-2016.csv` from https://www.kaggle.com/joniarroba/noshowappointments, then run
`py build_stats.py KaggleV2-May-2016.csv`. Commit `stats.json` (totals only), never the CSV. Open /insights.

Data credit: Joni Hoppen, Medical Appointment No Shows, CC BY-NC-SA 4.0 (non-commercial, share alike; `stats.json` carries the same licence). Check the licence on the Kaggle page before publishing.

## Test
`py -m pip install pytest` then `py -m pytest`
