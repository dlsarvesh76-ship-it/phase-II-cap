# Push Project to GitHub

This guide helps you push your entire **Banking Policy Website** project (Frontend, Backend, and Database migrations) to your GitHub repository:
👉 `https://github.com/dlsarvesh76-ship-it/phase-II-cap.git`

---

## Prerequisites: Install Git for Windows

If you don't have Git installed on your system yet:

1. Download Git from the official website:
   👉 **[https://git-scm.com/download/win](https://git-scm.com/download/win)**
2. Run the installer and click **Next** through the setup (default settings are recommended).
3. Once finished, open **PowerShell**, **Command Prompt**, or your **VS Code Terminal**.

---

## Step-by-Step Push Commands

Open your terminal in `D:\Banking-policy-website` and run the following commands in order:

### 1. Initialize Git Repository
```powershell
cd D:\Banking-policy-website
git init
```

### 2. Configure Your Git Identity (If not set already)
```powershell
git config user.name "dlsarvesh76"
git config user.email "dlsarvesh76@gmail.com"
```

### 3. Stage All Project Files
*(A `.gitignore` file has already been created for you to protect your virtual environment, passwords, and `.env` files).*
```powershell
git add .
```

### 4. Create Your Initial Commit
```powershell
git commit -m "Initial commit: Banking Policy Website with Frontend, Flask REST Backend, and MongoDB Database"
```

### 5. Set Main Branch & Connect Remote GitHub Repository
```powershell
git branch -M main
git remote add origin https://github.com/dlsarvesh76-ship-it/phase-II-cap.git
```

*(If the remote already exists, use `git remote set-url origin https://github.com/dlsarvesh76-ship-it/phase-II-cap.git`)*

### 6. Push Your Code to GitHub
```powershell
git push -u origin main
```

---

## Alternative: Using VS Code GUI

If you have this project open in VS Code:
1. Click the **Source Control** icon on the left sidebar (or press `Ctrl + Shift + G`).
2. Click **Initialize Repository**.
3. Type a message like `Initial commit` and click the **Commit** checkmark (`✓`).
4. Click **Publish Branch** or click the `...` menu > **Remote** > **Add Remote** and paste:
   `https://github.com/dlsarvesh76-ship-it/phase-II-cap.git`
5. Click **Push**.

---

> [!TIP]
> **Authentication Note:** If GitHub prompts you to authenticate during `git push`, you can sign in using your browser or use a **Personal Access Token (PAT)** from [GitHub Developer Settings](https://github.com/settings/tokens).
