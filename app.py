from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import or_
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import (
    LoginManager,
    UserMixin,
    login_user,
    login_required,
    logout_user,
    current_user,
)
import os


app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("GADGET_GROVE_SECRET", "future-proof")
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///gadget_blog.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = "login"
login_manager.login_message_category = "warning"


class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


class Post(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(120), nullable=False)
    summary = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    image_url = db.Column(db.String(350), nullable=True)
    category = db.Column(db.String(60), nullable=True)
    date_posted = db.Column(db.DateTime, default=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=True)
    author = db.relationship(
        "User", backref=db.backref("posts", lazy=True, cascade="all, delete-orphan")
    )
    comments = db.relationship(
        "Comment", backref="post", cascade="all, delete-orphan", lazy="dynamic"
    )

    def hero_image(self):
        return self.image_url or "https://images.unsplash.com/photo-1519389950473-47ba0277781c?auto=format&fit=crop&w=1200&q=60"


class Comment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    body = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    post_id = db.Column(db.Integer, db.ForeignKey("post.id"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    author = db.relationship("User", backref=db.backref("comments", lazy=True))


def seed_demo_posts():
    if Post.query.count() == 0:
        demo_user = User.query.filter_by(username="modder").first()
        if not demo_user:
            demo_user = User(username="modder")
            demo_user.set_password("gadgetgrove")
            db.session.add(demo_user)
            db.session.commit()

        posts = [
            Post(
                title="Everyday Carry Laptop",
                summary="Testing five ultra-thin laptops to find the perfect commuter companion.",
                content="""We cycled through the XPS 13, Zenbook S, MacBook Air M3, Framework 13, and Yoga 9i. Battery life, keyboard travel, and display brightness were the deciding factors. The Framework's modularity edged out the others for folks who like to tinker.""",
                image_url="https://images.unsplash.com/photo-1518770660439-4636190af475?auto=format&fit=crop&w=1200&q=60",
                category="Laptops",
                author=demo_user,
            ),
            Post(
                title="Noise-Canceling War",
                summary="Sony, Bose, and Apple each have a flagship ANC headphone—here’s what matters.",
                content="""Comfort, ANC strength, and multipoint pairing all play roles. Sony's WH-1000XM5 still offers the most customizable sound, Bose QuietComfort Ultra wins on comfort, and Apple's AirPods Max remain the pick for Apple-only users who love spatial audio.""",
                image_url="https://images.unsplash.com/photo-1484704849700-f032a568e944?auto=format&fit=crop&w=1200&q=60",
                category="Audio",
                author=demo_user,
            ),
            Post(
                title="Smart Home Starter Kit",
                summary="Setting up a Matter-ready smart home without the headaches.",
                content="""Use Thread border routers to avoid Wi-Fi congestion, stick with Matter-certified bulbs like Nanoleaf Essentials, and let a smart speaker (HomePod mini or Echo 4th gen) coordinate routines. The result: responsive scenes without juggling multiple apps.""",
                image_url="https://images.unsplash.com/photo-1498050108023-c5249f4df085?auto=format&fit=crop&w=1200&q=60",
                category="Smart Home",
                author=demo_user,
            ),
        ]
        db.session.add_all(posts)
        db.session.commit()

        commenter = User.query.filter_by(username="reader").first()
        if not commenter:
            commenter = User(username="reader")
            commenter.set_password("gadgetgrove")
            db.session.add(commenter)
            db.session.commit()

        sample_comments = [
            Comment(
                body="Love the Framework pick—upgraded my RAM last week with zero drama.",
                post=posts[0],
                author=commenter,
            ),
            Comment(
                body="Matter still confuses me but this breakdown helps a ton.",
                post=posts[2],
                author=demo_user,
            ),
        ]
        db.session.add_all(sample_comments)
        db.session.commit()


@app.route("/")
def index():
    query = request.args.get("q", "").strip()
    category = request.args.get("category", "").strip()
    base_query = Post.query.order_by(Post.date_posted.desc())
    if category:
        base_query = base_query.filter(Post.category.ilike(category))
    if query:
        like = f"%{query}%"
        posts = base_query.filter(
            or_(
                Post.title.ilike(like),
                Post.summary.ilike(like),
                Post.content.ilike(like),
            )
        ).all()
    else:
        posts = base_query.all()
    categories = (
        db.session.query(Post.category).filter(Post.category.isnot(None)).distinct().all()
    )
    return render_template(
        "index.html",
        posts=posts,
        query=query,
        category=category,
        categories=[c[0] for c in categories],
    )


@app.route("/post/<int:post_id>", methods=["GET", "POST"])
def post_detail(post_id):
    post = Post.query.get_or_404(post_id)
    if request.method == "POST":
        if not current_user.is_authenticated:
            flash("Log in to drop a comment.", "warning")
            return redirect(
                url_for("login", next=url_for("post_detail", post_id=post.id))
            )
        body = request.form.get("body", "").strip()
        if not body:
            flash("Comment cannot be empty.", "danger")
            return redirect(url_for("post_detail", post_id=post.id))
        comment = Comment(body=body, post=post, author=current_user)
        db.session.add(comment)
        db.session.commit()
        flash("Thanks for sharing! Comment posted.", "success")
        return redirect(url_for("post_detail", post_id=post.id, _anchor="comments"))
    comments = post.comments.order_by(Comment.created_at.desc()).all()
    return render_template("post.html", post=post, comments=comments)


@app.route("/add", methods=["GET", "POST"])
@login_required
def add_post():
    if request.method == "POST":
        title = request.form["title"]
        summary = request.form["summary"]
        content = request.form["content"]
        image_url = request.form.get("image_url")
        category = request.form.get("category")
        new_post = Post(
            title=title,
            summary=summary,
            content=content,
            image_url=image_url,
            category=category,
            author=current_user,
        )
        db.session.add(new_post)
        db.session.commit()
        flash("New gadget story published!", "success")
        return redirect(url_for("index"))
    return render_template("add_post.html")


@app.route("/edit/<int:post_id>", methods=["GET", "POST"])
@login_required
def edit_post(post_id):
    post = Post.query.get_or_404(post_id)
    if post.user_id != current_user.id:
        flash("You can only edit your own stories.", "danger")
        return redirect(url_for("post_detail", post_id=post.id))
    if request.method == "POST":
        post.title = request.form["title"]
        post.summary = request.form["summary"]
        post.content = request.form["content"]
        post.image_url = request.form.get("image_url")
        post.category = request.form.get("category")
        db.session.commit()
        flash("Post updated.", "info")
        return redirect(url_for("post_detail", post_id=post.id))
    return render_template("edit_post.html", post=post)


@app.route("/delete/<int:post_id>", methods=["POST"])
@login_required
def delete_post(post_id):
    post = Post.query.get_or_404(post_id)
    if post.user_id != current_user.id:
        flash("You can only delete your own stories.", "danger")
        return redirect(url_for("post_detail", post_id=post.id))
    db.session.delete(post)
    db.session.commit()
    flash("Post deleted.", "warning")
    return redirect(url_for("index"))


@app.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        flash("You are already signed in.", "info")
        return redirect(url_for("index"))
    if request.method == "POST":
        username = request.form["username"].strip().lower()
        password = request.form["password"]
        confirm = request.form["confirm_password"]
        if not username or not password:
            flash("Username and password are required.", "danger")
            return redirect(url_for("register"))
        if password != confirm:
            flash("Passwords do not match.", "danger")
            return redirect(url_for("register"))
        if User.query.filter_by(username=username).first():
            flash("Username already exists. Try another.", "warning")
            return redirect(url_for("register"))
        user = User(username=username)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        flash("Account created! Please log in.", "success")
        return redirect(url_for("login"))
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("index"))
    if request.method == "POST":
        username = request.form["username"].strip().lower()
        password = request.form["password"]
        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            login_user(user)
            flash("Welcome back!", "success")
            next_page = request.args.get("next")
            return redirect(next_page or url_for("index"))
        flash("Invalid username or password.", "danger")
    return render_template("login.html")


@app.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    flash("Signed out successfully.", "info")
    return redirect(url_for("index"))


@app.context_processor
def inject_year():
    return {"current_year": datetime.utcnow().year}


if __name__ == "__main__":
    with app.app_context():
        db.create_all()
        seed_demo_posts()
    app.run(debug=True, port=5006)

