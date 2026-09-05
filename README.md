#### Terminal 1 — Backend

```powershell
cd crc-prototype-demo-ready\backend
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python run.py
```
- `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process` — Run this if `.\.venv\Scripts\Activate.ps1` prompts an error.

Then:

`http://localhost:8080`

API documentation:

`http://localhost:8080/docs`


#### Terminal 2 — Frontend

```powershell
cd crc-prototype-demo-ready\frontend
npm install
npm run dev
```

Then open:

`http://localhost:5173`
