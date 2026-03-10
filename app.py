from flask import (
    Flask,
    flash,
    redirect,
    render_template,
    request,
    session,
    jsonify,
    url_for,
)

from flask_session import Session
from werkzeug.security import check_password_hash, generate_password_hash
from check import login_required

import mysql.connector

app = Flask(__name__)
app.secret_key = "sherry"  # Needed for session and flash messages

# Connecting to the database
mydb = mysql.connector.connect(
    host="localhost", user="root", password="", database="sprout"
)

cursor = mydb.cursor()

if mydb.is_connected():
    print("Connected to the database")
else:
    print("Failed to connect to the database")

# Configuring Flask session
app.config["SESSION_PERMANENT"] = False
app.config["SESSION_TYPE"] = "filesystem"
Session(app)


# Disable caching for all responses
@app.after_request
def add_header(response):
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response


@app.route("/", methods=["GET", "POST"])
def index():
    return render_template("index.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    # If already logged in, redirect to logout page
    if "name" in session:
        return redirect("/planning")
    if request.method == "POST":
        username = request.form.get("username")
        name = request.form.get("display_name")
        password = request.form.get("password")
        confirm_password = request.form.get("confirm_password")

        # Fetching the username from the database
        cursor.execute("SELECT username FROM user WHERE username = %s", (username,))
        exist_username = cursor.fetchone()

        # Check presence of all fields
        if not (username and name and password and confirm_password):
            flash("All fields are required!", "error")
            return render_template("register.html")
        # Check if password and confirm password match
        elif password != confirm_password:
            flash("Passwords do not match!", "error")
            return render_template("register.html")
        # Checking if username already exists
        elif exist_username:
            flash("Username already exists!", "error")
            return render_template("register.html")
        else:
            # storing display name
            session["display"] = name

            # Insert the new user into the database
            cursor.execute(
                "INSERT INTO user (UserName, Name, PasswordHash) VALUES (%s, %s, %s)",
                (username, name, generate_password_hash(password)),
            )
            mydb.commit()
            return redirect("/login")

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if "name" in session:
        return redirect("/planning")
    if request.method == "POST":

        name = request.form.get("username")
        password = request.form.get("password")

        # Fetching the user from the database
        cursor.execute(
            "SELECT PasswordHash, Name FROM user WHERE UserName = %s", (name,)
        )
        user = cursor.fetchone()

        # Checking validation of the login
        if not name or not password:
            flash("Username and password are required!", "error")
            return render_template("login.html")
        elif user is None:
            flash("Username does not exist! Try again!", "error")
            return render_template("login.html")
        elif not check_password_hash(user[0], password):
            flash("Incorrect password! Try again!", "error")
            return render_template("login.html")
        else:
            session["display"] = user[1]
            session["name"] = name
            return redirect("/planning")
    return render_template("login.html")


@app.route("/logout", methods=["GET", "POST"])
def logout():
    session.clear()
    return redirect("/")


@app.route("/planning", methods=["GET", "POST"])
@login_required
def planning():
    name = session.get("name")
    cursor.execute("SELECT * FROM lists WHERE UserName = %s", (name,))
    lists = cursor.fetchall()
    return render_template(
        "planning.html", lists=lists, name=name, display=session.get("display")
    )


@app.route("/create", methods=["POST", "GET"])
@login_required
def create():
    if request.method == "POST":
        title = request.form.get("ListTitle")

        if not title:
            flash("Title is required!", "error")
            return render_template("create.html", name=session.get("name"))

        # Insert the new list into the database
        try:
            # duuplicte
            cursor.execute(
                "SELECT name FROM lists WHERE name = %s AND UserName = %s",
                (title, session.get("name")),
            )
            pre = cursor.fetchone()

            if pre:
                raise ValueError("duplicate list")

            cursor.execute(
                "INSERT INTO lists (name, UserName) VALUES (%s, %s)",
                (title, session.get("name")),
            )
            mydb.commit()

            flash("List successfully added! ")
        except (mysql.connector.Error, ValueError) as err:
            flash(f"Error creating list: {err}", "error")
            return render_template("create.html", name=session.get("name"))

    return render_template("create.html", name=session.get("name"))


@app.route("/add", methods=["GET", "POST"])
@login_required
def add():
    name = session.get("name")

    # Prefer consistent param name from both GET and POST
    title = request.args.get("data") or request.args.get("title")

    if not title:
        flash("Invalid access — no title specified", "error")
        return redirect("/planning")

    # Get the list_id for the title and user
    cursor.execute(
        "SELECT list_id FROM lists WHERE name = %s AND userName = %s", (title, name)
    )
    list_id_result = cursor.fetchone()

    if list_id_result is None:
        flash("List not found", "error")
        return redirect("/planning")

    list_id = list_id_result[0]

    if request.method == "POST":
        description = request.form.get("des")

        if not description:
            flash("Item name is required!", "error")
        else:
            # Check for duplicates
            cursor.execute(
                "SELECT * FROM list_items WHERE list_id = %s AND description = %s",
                (list_id, description),
            )
            present = cursor.fetchone()

            if present:
                flash("No duplicates allowed!", "error")
            else:
                # Insert the new item
                cursor.execute(
                    "INSERT INTO list_items (list_id, description) VALUES (%s, %s)",
                    (list_id, description),
                )
                mydb.commit()
                return redirect(url_for("check", data=title))

    # Refresh items for the list
    cursor.execute(
        "SELECT description, completion, item_id, list_id FROM list_items WHERE list_id = %s",
        (list_id,),
    )
    items = cursor.fetchall()

    return render_template("add.html", items=items, title=title, name=name)


@app.route("/delete", methods=["GET", "POST"])
@login_required
def delete():
    user = session.get("name")
    list_name = request.args.get("id")  # For list deletion
    item_id = request.args.get("item_id")  # For item deletion
    list_id = request.args.get("list_id")  # Used for both

    try:
        # when deeting item
        if list_name and list_id:
            # Delete entire list
            cursor.execute(
                "DELETE FROM lists WHERE UserName = %s AND name = %s", (user, list_name)
            )
            mydb.commit()

            # Delete all items in that list
            cursor.execute("DELETE FROM list_items WHERE list_id = %s", (list_id,))
            mydb.commit()

            # Refresh lists
            cursor.execute("SELECT * FROM lists WHERE UserName = %s", (user,))
            lists = cursor.fetchall()

            return render_template(
                "planning.html", lists=lists, name=user, display=session.get("display")
            )

        elif item_id and list_id:
            # Delete specific item
            cursor.execute("DELETE FROM list_items WHERE item_id = %s", (item_id,))
            mydb.commit()
            print("Deleted item:", item_id, "from list:", list_id)

            # Get remaining items
            cursor.execute(
                "SELECT description, completion, item_id, list_id FROM list_items WHERE list_id = %s",
                (list_id,),
            )
            items = cursor.fetchall()

            # Get list title
            cursor.execute(
                "SELECT name FROM lists WHERE list_id = %s AND UserName = %s",
                (list_id, user),
            )
            result = cursor.fetchone()
            title = result[0] if result else "Unnamed List"

            # Chnging tt
            cursor.execute("SELECT DISTINCT list_id FROM list_items")
            listI = cursor.fetchall()
            for (id,) in listI:
                cursor.execute(
                    """
                SELECT COUNT(*) FROM list_items
                WHERE list_id = %s AND completion != 1
                """,
                    (id,),
                )
                (incomplete_count,) = cursor.fetchone()

                if incomplete_count == 0:
                    # All items are complete; update the list status
                    cursor.execute(
                        """
                        UPDATE lists
                        SET status = 1
                        WHERE list_id = %s
                    """,
                        (id,),
                    )
                # Not complete
                else:
                    cursor.execute(
                        """
                        UPDATE lists
                        SET status = 0
                        WHERE list_id = %s
                    """,
                        (id,),
                    )

            return render_template("add.html", items=items, title=title, name=user)

        else:
            flash("Invalid delete request — missing required parameters.", "error")
            return redirect("/planning")

    except mysql.connector.Error as err:
        flash(f"Database error: {err}", "error")
        return redirect("/planning")


@app.route("/check", methods=["POST", "GET"])
def check():
    if request.method == "POST":
        try:
            data = request.get_json()
            item_id = data["id"]
            completed = data["completed"]
            if completed:
                status = 1
            else:
                status = 0

            cursor.execute(
                """
                UPDATE list_items 
                SET completion = %s 
                WHERE item_id = %s  # Changed from list_id to match your data
            """,
                (status, item_id),
            )
            mydb.commit()  # Fixed from mydb.commit()

            # Setting status accordingly
            # First, get all list_ids
            cursor.execute("SELECT DISTINCT list_id FROM list_items")
            list_id = cursor.fetchall()
            for (list_id,) in list_id:
                cursor.execute(
                    """
                SELECT COUNT(*) FROM list_items
                WHERE list_id = %s AND completion != 1
                """,
                    (list_id,),
                )
                (incomplete_count,) = cursor.fetchone()

                if incomplete_count == 0:
                    # All items are complete; update the list status
                    cursor.execute(
                        """
                        UPDATE lists
                        SET status = 1
                        WHERE list_id = %s
                    """,
                        (list_id,),
                    )
                # Not complete
                else:
                    cursor.execute(
                        """
                        UPDATE lists
                        SET status = 0
                        WHERE list_id = %s
                    """,
                        (list_id,),
                    )

            return jsonify(
                {"status": "success", "id": item_id, "new_status": completed}
            )

        except Exception as e:
            return jsonify({"status": "error", "message": str(e)}), 500

    # Adding an item make removing item
    if request.method == "GET":
        title = request.args.get("data")

        # SET completed to 0
        cursor.execute("UPDATE lists SET status = 0 WHERE name = %s", (title,))
        mydb.commit()

        # get list items
        cursor.execute(
            "SELECT description, completion, item_id,list_id FROM list_items WHERE list_id = (SELECT list_id FROM lists WHERE name = %s)",
            (title,),
        )

        items = cursor.fetchall()

        return render_template(
            "add.html", items=items, title=title, name=session.get("name")
        )


if __name__ == "__main__":
    app.run(debug=True)
