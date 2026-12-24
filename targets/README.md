# Your own apps as targets

Each folder starts one app on this machine so Warrant can scan the local copy. Never point Warrant at a deployed site. Run one target at a time.

| Target | Screen | API | First time |
|---|---|---|---|
| CivicFix | http://localhost:3000 | http://localhost:4000 | `.\targets\civicfix\start.ps1 -Path <folder> -Setup` |
| Ekmat | http://localhost:5173 | http://localhost:8000 | `.\targets\ekmat\start.ps1 -Path <folder> -Setup` |

Add `-Scan` before a scan. It swaps the paid service keys for fake ones. CivicFix always uses the throwaway database in `civicfix/docker-compose.yml`, never the one in its own `.env`.
