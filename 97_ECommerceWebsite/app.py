import os
from typing import Any

import stripe
from dotenv import load_dotenv
from flask import (
    Flask,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from flask_login import (
    LoginManager,
    current_user,
    login_required,
    login_user,
    logout_user,
)

from models import Order, OrderItem, Product, User, db
from seed import seed_products

load_dotenv()


def create_app(test_config: dict[str, Any] | None = None) -> Flask:
    app = Flask(__name__)
    app.config.from_mapping(
        SECRET_KEY=os.getenv("FLASK_SECRET_KEY", "dev-secret-key-change-me"),
        SQLALCHEMY_DATABASE_URI=os.getenv("DATABASE_URL", "sqlite:///store.db"),
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        STRIPE_SECRET_KEY=os.getenv("STRIPE_SECRET_KEY", ""),
        STRIPE_PUBLISHABLE_KEY=os.getenv("STRIPE_PUBLISHABLE_KEY", ""),
    )

    if test_config:
        app.config.update(test_config)

    db.init_app(app)

    login_manager = LoginManager()
    login_manager.login_view = "login"
    login_manager.login_message_category = "info"
    login_manager.init_app(app)

    @login_manager.user_loader
    def load_user(user_id: str) -> User | None:
        return db.session.get(User, int(user_id))

    with app.app_context():
        db.create_all()
        seed_products()

    def get_cart() -> dict[str, int]:
        cart = session.get("cart", {})
        if not isinstance(cart, dict):
            return {}
        return {str(k): int(v) for k, v in cart.items() if int(v) > 0}

    def save_cart(cart: dict[str, int]) -> None:
        session["cart"] = cart
        session.modified = True

    def build_cart_summary() -> tuple[list[dict[str, Any]], int]:
        cart = get_cart()
        if not cart:
            return [], 0
        product_ids = [int(pid) for pid in cart.keys()]
        products = Product.query.filter(Product.id.in_(product_ids), Product.active.is_(True)).all()
        product_map = {p.id: p for p in products}
        items: list[dict[str, Any]] = []
        total_cents = 0
        for pid_str, qty in cart.items():
            product = product_map.get(int(pid_str))
            if not product:
                continue
            line_total = product.price_cents * qty
            total_cents += line_total
            items.append(
                {
                    "product": product,
                    "quantity": qty,
                    "line_total_cents": line_total,
                }
            )
        return items, total_cents

    @app.context_processor
    def inject_globals() -> dict[str, Any]:
        cart = get_cart()
        return {
            "cart_count": sum(cart.values()),
            "stripe_configured": bool(app.config.get("STRIPE_SECRET_KEY")),
        }

    # --- Storefront ---

    @app.route("/")
    def index():
        category = request.args.get("category", "").strip()
        query_text = request.args.get("q", "").strip()

        q = Product.query.filter_by(active=True)
        if category:
            q = q.filter(Product.category == category)
        if query_text:
            like = f"%{query_text}%"
            q = q.filter(Product.name.ilike(like) | Product.description.ilike(like))

        products = q.order_by(Product.id.asc()).all()
        categories = [
            row[0]
            for row in db.session.query(Product.category)
            .filter_by(active=True)
            .distinct()
            .order_by(Product.category.asc())
            .all()
        ]
        return render_template(
            "index.html",
            products=products,
            categories=categories,
            active_category=category,
            search_query=query_text,
        )

    @app.route("/product/<slug>")
    def product_detail(slug: str):
        product = Product.query.filter_by(slug=slug, active=True).first_or_404()
        related = (
            Product.query.filter(Product.category == product.category, Product.id != product.id, Product.active.is_(True))
            .limit(3)
            .all()
        )
        return render_template("product.html", product=product, related=related)

    # --- Cart ---

    @app.route("/cart")
    def cart_view():
        items, total_cents = build_cart_summary()
        return render_template("cart.html", items=items, total_cents=total_cents)

    @app.route("/cart/add/<int:product_id>", methods=["POST"])
    def cart_add(product_id: int):
        product = Product.query.filter_by(id=product_id, active=True).first_or_404()
        qty = max(1, min(20, request.form.get("quantity", 1, type=int)))
        cart = get_cart()
        key = str(product.id)
        cart[key] = min(20, cart.get(key, 0) + qty)
        save_cart(cart)
        flash(f"Added {product.name} to your cart.", "success")
        next_url = request.form.get("next") or url_for("cart_view")
        return redirect(next_url)

    @app.route("/cart/update/<int:product_id>", methods=["POST"])
    def cart_update(product_id: int):
        qty = request.form.get("quantity", 1, type=int)
        cart = get_cart()
        key = str(product_id)
        if qty <= 0:
            cart.pop(key, None)
        else:
            cart[key] = min(20, qty)
        save_cart(cart)
        return redirect(url_for("cart_view"))

    @app.route("/cart/remove/<int:product_id>", methods=["POST"])
    def cart_remove(product_id: int):
        cart = get_cart()
        cart.pop(str(product_id), None)
        save_cart(cart)
        flash("Item removed from cart.", "info")
        return redirect(url_for("cart_view"))

    # --- Auth ---

    @app.route("/register", methods=["GET", "POST"])
    def register():
        if current_user.is_authenticated:
            return redirect(url_for("index"))

        if request.method == "POST":
            name = request.form.get("name", "").strip()
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")

            if not name or not email or len(password) < 6:
                flash("Please provide a name, valid email, and password (at least 6 characters).", "error")
                return render_template("register.html"), 400

            if User.query.filter_by(email=email).first():
                flash("An account with that email already exists.", "error")
                return render_template("register.html"), 400

            user = User(name=name, email=email)
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            login_user(user)
            flash("Welcome! Your account has been created.", "success")
            return redirect(url_for("index"))

        return render_template("register.html")

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if current_user.is_authenticated:
            return redirect(url_for("index"))

        if request.method == "POST":
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")
            user = User.query.filter_by(email=email).first()

            if user and user.check_password(password):
                login_user(user)
                flash("Signed in successfully.", "success")
                next_page = request.args.get("next")
                return redirect(next_page or url_for("index"))

            flash("Invalid email or password.", "error")
            return render_template("login.html"), 401

        return render_template("login.html")

    @app.route("/logout", methods=["POST"])
    @login_required
    def logout():
        logout_user()
        flash("You have been signed out.", "info")
        return redirect(url_for("index"))

    # --- Stripe Checkout & Orders ---

    @app.route("/create-checkout-session", methods=["POST"])
    @login_required
    def create_checkout_session():
        items, total_cents = build_cart_summary()
        if not items:
            flash("Your cart is empty.", "error")
            return redirect(url_for("cart_view"))

        stripe_key = app.config.get("STRIPE_SECRET_KEY", "")
        if not stripe_key:
            flash("Stripe is not configured yet. Set STRIPE_SECRET_KEY in your .env file.", "error")
            return redirect(url_for("cart_view"))

        stripe.api_key = stripe_key

        order = Order(user_id=current_user.id, status="pending", total_cents=total_cents)
        for entry in items:
            product = entry["product"]
            order.items.append(
                OrderItem(
                    product_id=product.id,
                    quantity=entry["quantity"],
                    price_cents=product.price_cents,
                )
            )
        db.session.add(order)
        db.session.flush()

        line_items = [
            {
                "price_data": {
                    "currency": "usd",
                    "product_data": {
                        "name": entry["product"].name,
                        "description": entry["product"].subtitle or entry["product"].category,
                    },
                    "unit_amount": entry["product"].price_cents,
                },
                "quantity": entry["quantity"],
            }
            for entry in items
        ]

        checkout_session = stripe.checkout.Session.create(
            mode="payment",
            line_items=line_items,
            customer_email=current_user.email,
            client_reference_id=str(order.id),
            success_url=url_for("checkout_success", _external=True) + "?session_id={CHECKOUT_SESSION_ID}",
            cancel_url=url_for("checkout_cancel", _external=True) + f"?order_id={order.id}",
        )

        order.stripe_session_id = checkout_session.id
        db.session.commit()
        return redirect(checkout_session.url, code=303)

    @app.route("/checkout/success")
    @login_required
    def checkout_success():
        session_id = request.args.get("session_id", "").strip()
        order = None
        if session_id:
            order = Order.query.filter_by(stripe_session_id=session_id, user_id=current_user.id).first()
            if order and order.status != "paid":
                order.status = "paid"
                db.session.commit()
        save_cart({})
        return render_template("success.html", order=order)

    @app.route("/checkout/cancel")
    @login_required
    def checkout_cancel():
        order_id = request.args.get("order_id", type=int)
        if order_id:
            order = Order.query.filter_by(id=order_id, user_id=current_user.id).first()
            if order and order.status == "pending":
                order.status = "cancelled"
                db.session.commit()
        return render_template("cancel.html")

    @app.route("/orders")
    @login_required
    def orders_view():
        orders = (
            Order.query.filter_by(user_id=current_user.id)
            .order_by(Order.created_at.desc())
            .all()
        )
        return render_template("orders.html", orders=orders)

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True, port=5000)
