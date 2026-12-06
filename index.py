"""Intrare pentru proiectele Vercel la care Root Directory a rămas rădăcina repo-ului.

Aplicația e în folderul gim_app/ (recomandat: Root Directory = gim_app). Fișierul ăsta o pornește și de aici.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "gim_app"))

from flask import Flask  # noqa: E402

app = Flask(__name__)     # Vercel caută rândul ăsta; e înlocuit imediat de aplicația din gim_app/app.py

import app as _gim_entry  # noqa: E402  (aplicația, sau pagina cu motivul dacă nu poate porni)

app = _gim_entry.app
