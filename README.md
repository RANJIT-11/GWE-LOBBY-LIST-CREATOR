# GWE ESPORTS – Lobby List Generator

A standalone runnable version of the uploaded code. It includes WhatsApp team extraction, editable team preview, separate B2B 3 / B2B 4 / B2B 6 channel management, lobby generation, channel-shortage confirmation, and copy actions.

## Requirements
- Python 3.10 or newer
- Internet connection only to install Flask and pytest (the app itself runs locally)

## Windows setup
1. Extract `GWE_Lobby_Generator_Password_Free.zip` into a folder.
2. Open that folder in VS Code.
3. Open Terminal → New Terminal.
4. Create a virtual environment:

   ```powershell
   py -m venv .venv
   .venv\Scripts\activate
   ```

5. Install dependencies:

   ```powershell
   python -m pip install -r requirements.txt
   ```

6. Start the app:

   ```powershell
   python app.py
   ```

7. Open http://127.0.0.1:5000. No login or password is required.

## macOS / Linux setup

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

Then open http://127.0.0.1:5000.

## How to use
1. In Channel Management, choose B2B 3 MAPS, B2B 4 MAPS, or B2B 6 MAPS.
2. Add the channel name and full `https://` link. Add all channel links for each lobby type separately.
3. In Generate Lobby List, choose the lobby type and teams-per-lobby count.
4. Paste WhatsApp chat messages or plain team names, then click **Extract teams**.
5. Review the extracted team names. Edit, add, or delete entries as needed.
6. If similar names are flagged, confirm each one is a separate team or delete the accidental duplicate.
7. Click **Generate lobbies**. If there are not enough links for the required number of lobbies, add more links or confirm reuse.
8. Copy individual lobby details or all lobby details.

## Data storage
Channel links are saved in `gwe_lobby.db` (SQLite) in the project folder and remain after restarting the app. Do not delete this file unless you want to erase saved channel data.

## Important notes
- This version has no login screen or password. Anyone who can access the website can use the app and edit channel settings. Do not publish the link if you need private access.
- The uploaded ZIP contained only `team_extractor.py`, `channels.py`, `admin_channels.html`, and tests. It did not contain the original project's `db.py`, `auth.py`, Flask app factory, or MongoDB configuration. Therefore the uploaded `channels.py` could not run as supplied. This corrected package is self-contained and uses SQLite so it can be started and tested immediately.
- Team names retain their original spelling and capitalization in the generated output; the earlier HTML was converting names to uppercase. That has been corrected.
- Channel links are strictly isolated by lobby type. All enabled links for the selected type appear under MUST JOIN in each generated list.
- WhatsApp output uses SLOT 01 :- through SLOT 12 :- (or the configured slots-per-lobby count), including blank slots when a lobby is not full.
- The local development server is bound to `127.0.0.1`; do not expose it publicly without proper deployment security and HTTPS. This password-free build is intended for use where public access is acceptable.


## Permanent GWE ESPORTS links

These links are hard-coded as organization-wide defaults and are included in every generated B2B 3, B2B 4, and B2B 6 list. They are separate from the editable per-lobby-type channel settings.

- MAIN: https://whatsapp.com/channel/0029Vb6HUx4FnSz3UeuKme3R
- MINI: https://whatsapp.com/channel/0029VbDxzYHIt5s0wbIZ8J2x
- TEAM FINDING: https://whatsapp.com/channel/0029VbDxzYHIt5s0wbIZ8J2x
- EXP TOURNAMENT: https://whatsapp.com/channel/0029Vb939uj2kNFuB6NJZ93A
- Instagram: https://www.instagram.com/grindwith_exp
- YouTube: https://youtube.com/@exp_org

The TEAM FINDING and MINI labels intentionally use the same URL, as supplied.
