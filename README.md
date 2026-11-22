# Godot Relay Api

Python 3.14

## Setup
#### Windows
```
python -m venv venv
.\venv\Scripts\Activate.ps1
```

##### Enabling scripts on Windows
```
Set-ExecutionPolicy -ExecutionPolicy Bypass -Scope Process
```

#### MacOS / Linux
```
python3 -m venv venv
source venv/bin/activate
```

---

```
pip install -r requirements.txt
uvicorn server:app --reload
```

## Testing

Available at `http://localhost:8000/docs`

