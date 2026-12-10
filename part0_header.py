#@ part0_header.py · owner M1 (Team Lead & Integrator)
#@ module docstring and imports (top of main.py)
#@ This is one piece of main.py; it does not run on its own. M1 joins all the
#@ pieces with assemble.py. Lines starting with #@ are removed when joining.
"""
Gaming Arcade Management System
================================
A FastAPI service that runs a game arcade: players top up a play card at the
counter, swipe it at machines to play, and the manager watches the business.

Run:
    pip install -r requirements.txt
    uvicorn main:app --reload
    then open http://127.0.0.1:8000/docs

Clean start: stop the server, delete the four .json files, start it again.

The file has five sections, always in this order:
    1 · Settings    2 · Storage    3 · Models    4 · Helpers    5 · Endpoints
"""

import copy
import json
import os
from datetime import date
from typing import List, Literal, Optional

from fastapi import FastAPI, Header, HTTPException, Query, Response
from pydantic import BaseModel, Field


