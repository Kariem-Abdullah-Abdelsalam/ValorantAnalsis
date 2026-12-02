# 🎯 Valorant Match Coach

A Python-based tool that fetches your latest VALORANT match data using the **HenrikDev API**, analyzes your in-game performance, and generates a structured JSON report that can be used for personal review or AI-assisted coaching.

The goal is simple: go beyond basic K/D stats and start understanding your performance, round patterns, and areas that may need improvement.

> 🚧 **Project Status: Work in Progress**
>
> This is an experimental personal project. Some round-level calculations and event timestamps are still being reviewed, so treat detailed timing statistics as experimental for now.

---

## ✨ Features

The current version can:

- Fetch your latest VALORANT match.
- Retrieve your current competitive rank and RR when available.
- Identify the agent you played and its role.
- Calculate basic performance statistics:
  - K/D ratio
  - ACS (Average Combat Score)
  - ADR (Average Damage per Round)
  - Headshot percentage
- Analyze round-level events:
  - First Bloods
  - First Deaths
  - Death timing categories
  - Weapons used for kills
  - Selected round highlights
- Collect sample death coordinates.
- Generate a structured JSON coaching report.
- Save reports locally in a `match_reports/` folder.
- Copy the generated report to your clipboard.

---

## 🧰 Requirements

Before running the project, make sure you have:

- Python 3.10 or newer.
- A HenrikDev API key.
- An internet connection.
- A VALORANT Riot ID (`Name#Tag`).

No advanced Python knowledge is required. Just follow the steps below.

---

## 🐍 1. Install Python

If you don't have Python installed, download it from the official website:

**[Download Python](https://www.python.org/downloads/)**

### Windows users

1. Open the Python download page.
2. Download the installer for Windows.
3. Run the installer.
4. Make sure to enable **"Add Python to PATH"** if that option is shown.
5. Complete the installation.

To verify that Python is installed, open Command Prompt or PowerShell and run:

```bash
python --version
```

You should see something similar to:

```text
Python 3.x.x
```

If the command doesn't work, try:

```bash
py --version
```

Official installation guide: [Using Python on Windows](https://docs.python.org/3/using/windows.html)

---

## 🔑 2. Get Your HenrikDev API Key

This project uses the unofficial HenrikDev VALORANT API to retrieve match information.

You need an API key to communicate with the service.

### Follow these steps:

1. Join the [HenrikDev Discord server](https://discord.gg/X3GaVkX2YN).
2. Open the [HenrikDev API Dashboard](https://api.henrikdev.xyz/dashboard/).
3. Sign in and follow the instructions to generate an API key.
4. Copy your API key and keep it somewhere safe.

You can find the API documentation here:

- [HenrikDev Documentation](https://docs.henrikdev.xyz/)
- [API Reference](https://api.henrikdev.xyz/docs)

**Important:** Your API key is private. Never share it or upload it to GitHub.

---

## 📥 3. Download the Project

You can either clone the repository using Git:

```bash
git clone YOUR_REPOSITORY_URL
```

Or:

1. Open this repository on GitHub.
2. Click the green **Code** button.
3. Select **Download ZIP**.
4. Extract the downloaded folder.

Open your terminal inside the project folder.

---

## 📦 4. Install Dependencies

The project uses two external Python libraries:

- `requests` — to send HTTP requests to the API.
- `pyperclip` — to copy the generated report to your clipboard.

Install them using:

```bash
python -m pip install requests pyperclip
```

If you're using Windows and `python` doesn't work, try:

```bash
py -m pip install requests pyperclip
```

---

## ⚙️ 5. Configure Your API Key

There are two ways to provide your API key.

### Option A: Use a `.env` file (Recommended)

Inside the project folder, create a new file named:

```text
.env
```

Add the following line:

```env
HENRIK_API_KEY=YOUR_API_KEY_HERE
```

Replace `YOUR_API_KEY_HERE` with your actual API key.

For example:

```env
HENRIK_API_KEY=your_actual_key
```

Do not add quotation marks unless you have a specific reason to.

### Option B: Use an Environment Variable

You can also set the key directly in your terminal.

**Windows PowerShell:**

```powershell
$env:HENRIK_API_KEY="YOUR_API_KEY_HERE"
```

This setting applies to the current PowerShell session.

---

## 🎮 6. Set Your Riot ID

The script needs to know which player to analyze.

You can pass your Riot ID when running the script:

```bash
python functions.py RiotName RiotTag
```

For example:

```bash
python functions.py PlayerName 1234
```

Replace `PlayerName` and `1234` with your own Riot ID.

Alternatively, you can edit the default values inside `functions.py`:

```python
DEFAULT_RIOT_NAME = "YourName"
DEFAULT_RIOT_TAG = "YourTag"
```

**Note:** Do not include the `#` symbol in the name or tag.

---

## ▶️ 7. Run the Project

Once everything is configured, run:

```bash
python functions.py
```

Or provide a Riot ID directly:

```bash
python functions.py YourName YourTag
```

The script will:

1. Detect your account region.
2. Fetch your latest match.
3. Retrieve your rank information if available.
4. Analyze your performance.
5. Generate a JSON report.
6. Save the report locally.
7. Attempt to copy the report to your clipboard.

---

## 📂 8. Where Can I Find My Report?

After a successful run, a folder named `match_reports` will be created automatically.

Your reports will be saved there as JSON files.

Example:

```text
Valorant-Match-Coach/
│
├── functions.py
├── .env
├── .gitignore
│
└── match_reports/
    └── PlayerName_1234_ascent_20261203_120000.json
```

Each report contains information about the match and your performance.

You can open the JSON file using:

- Visual Studio Code
- Notepad++
- Any text editor
- Any JSON viewer

You can also copy the report directly from your clipboard and paste it into an AI assistant for further analysis.

---

## 📊 9. Understanding the Report

The generated report is divided into four main sections.

| Section | Description |
|---|---|
| `coach_context` | Your agent, role, rank, and coaching focus |
| `match_overview` | Match ID, map, mode, score, and date |
| `player_performance` | K/D/A, K/D ratio, ACS, ADR, and HS% |
| `round_by_round_patterns` | First Bloods, First Deaths, death timing, weapons, and round highlights |

The report is designed to provide structured information that can help identify patterns across your matches.

**Keep in mind:** Statistics describe what happened, but they do not always explain why it happened. Reviewing gameplay footage is still important for understanding decision-making and positioning.

---

## ⚠️ Known Limitations

This project is still under development.

Some current limitations include:

- Round event timestamps need further validation.
- Death timing classification is experimental when event timestamps are missing.
- Round indexing and event-to-round matching need additional testing.
- The current version analyzes only the latest match.
- Some API endpoints may fail or become unavailable.
- Clipboard functionality may depend on your operating system configuration.

Do not treat experimental round-level statistics as definitive coaching conclusions.

---

## 🔒 Security & Privacy

Please follow these rules:

- Never upload your `.env` file.
- Never commit your API key.
- Do not share API keys in screenshots or public discussions.
- Respect player privacy and obtain consent before using another player's data.
- Follow HenrikDev's API rules and usage policies.

A basic `.gitignore` should include:

```gitignore
.env
__pycache__/
*.py[cod]
match_reports/
```

This prevents your API key and locally generated reports from being accidentally committed.

---

## 🛠️ Tech Stack

- **Python** — Main programming language.
- **Requests** — HTTP communication.
- **Pyperclip** — Clipboard integration.
- **JSON** — Structured report output.
- **HenrikDev API** — VALORANT match and account data.

---

## 🚀 Future Improvements

Some ideas for future versions:

- Analyze multiple matches instead of only the latest one.
- Track performance trends over time.
- Improve round-by-round event analysis.
- Add more detailed utility and combat analysis.
- Improve death timing and positioning insights.
- Build a more advanced AI coaching workflow.
- Add visual dashboards for match statistics.

---

## 🤝 Contributing

Contributions, suggestions, bug reports, and feedback are welcome!

If you find a bug or have an idea for improvement, feel free to open an issue or submit a pull request.

---

## ⚖️ Disclaimer

This project is not affiliated with, endorsed by, or officially connected to Riot Games.

VALORANT and all related assets are trademarks or registered trademarks of Riot Games, Inc.

This project uses the unofficial HenrikDev API. Please review its documentation and usage policies before using it.

---

**Built with Python, curiosity, and a desire to understand the game beyond the scoreboard. 🎯**
