# Step-by-step guide (Windows + VS Code)

## A. Install once
1. Python (python.org). Tick "Add python.exe to PATH".
2. VS Code (code.visualstudio.com) and its Python extension by Microsoft.
3. Git (git-scm.com). Keep the default options.

## B. Run it
1. Right-click the zip, Extract All.
2. VS Code: File > Open Folder > the folder with app.py.
3. Terminal > New Terminal, then:

       py -m pip install -r requirements.txt
       $env:GEMINI_API_KEY="paste-your-key"
       $env:ADMIN_PASSWORD="choose-a-long-password"
       py app.py

4. Open http://localhost:5000 (also /visit, /insights, /dashboard, /inbox).
5. Stop with Ctrl + C. Keys typed this way are forgotten when the terminal closes.

## C. Put it on GitHub
1. Never type a key or password into any project file.
2. In VS Code open Source Control (branch icon).
3. Choose "Publish to GitHub", sign in, and select the intended repository.
4. Before publishing publicly, check for API keys, passwords, personal or health details, `.env`, `.db`, and source `.csv` files.

Use this method, not drag-and-drop on the website, which ignores .gitignore.

## D. Make it live (Render)
1. render.com > New > Web Service > your repository > Free.
2. Build: pip install -r requirements.txt
3. Start: gunicorn app:app
4. Environment: add GEMINI_API_KEY and ADMIN_PASSWORD.
5. Open the address a few minutes before your demo; free servers sleep.

## If a key leaks
Delete it at the provider straight away and create a new one. Removing the file is not enough,
because Git keeps history.

## If something fails
- "py is not recognized": reinstall Python with the PATH option, restart VS Code.
- Reply says "built-in answers": read the terminal line that says which provider failed.
