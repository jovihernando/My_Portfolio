from flask import Flask, render_template

app = Flask(__name__)

@app.route("/")
def home():
    return render_template("index.html", page="home")

@app.route("/about")
def about():
    return render_template("about.html", page="about")

@app.route("/skills")
def skills():
    return render_template("skills.html", page="skills")

@app.route("/projects")
def projects():
    return render_template("projects.html", page="projects")

@app.route("/contact")
def contact():
    return render_template("contacts.html", page="contact")

if __name__ == "__main__":
    app.run(debug=True)