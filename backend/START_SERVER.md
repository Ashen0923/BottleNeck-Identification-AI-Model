# How to Start the Web App

## Option 1: Using Command Line (Recommended)

### Windows PowerShell:
1. Open PowerShell
2. Navigate to the backend directory:
   ```powershell
   cd E:\line-balancing-bottleneck\backend
   ```
3. Run the app:
   ```powershell
   python app.py
   ```

### Windows Command Prompt:
1. Open Command Prompt (cmd)
2. Navigate to the backend directory:
   ```cmd
   cd E:\line-balancing-bottleneck\backend
   ```
3. Run the app:
   ```cmd
   python app.py
   ```

## Option 2: Using the Batch File (Windows)

Double-click `start_server.bat` in the `backend` folder

## Option 3: Using PowerShell Script

Right-click `start_server.ps1` and select "Run with PowerShell"

## After Starting

Once the server starts, you'll see:
```
 * Running on http://0.0.0.0:6010
```

Open your web browser and go to:
```
http://localhost:6010
```

## Important Notes

1. **Make sure you're in the `backend` directory** when running `python app.py`
2. **Install dependencies first** if you haven't:
   ```powershell
   pip install -r requirements.txt
   ```
3. The app will automatically create `templates/` and `static/` directories if they don't exist

## Troubleshooting

- If you get "Module not found" errors, install requirements:
  ```powershell
  pip install -r requirements.txt
  ```
- If port 6010 is already in use, change the port in `app.py` (line 468)
- Make sure Python is in your PATH environment variable



