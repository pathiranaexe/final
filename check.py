from functools import wraps
from flask import session, redirect, url_for, flash, render_template


def login_required(func):
    # check if the user is logged in
    @wraps(func)
    def wrapper(*args, **kwargs):
        if not session.get("name"):
            return redirect(url_for("login"))
        return func(*args, **kwargs)

    return wrapper
