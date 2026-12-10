"""Blueprint giao diện khách hàng: Catalog, Biến thể, Chi tiết, So sánh, Giỏ hàng, Đặt hàng, Bảo hành & RMA."""

from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for

from shop_camera.forms import (
    CheckoutForm,
    CustomerAddressForm,
    CustomerLoginForm,
    CustomerRegisterForm,
    ProductReviewForm,
    ServiceTicketForm,
)
from shop_camera.services.cart import get_cart_details, make_cart_key, parse_cart_key
from shop_camera.services.catalog import (
    add_product_review,
    check_review_eligibility,
    get_compare_products,
    get_product_detail,
    get_recent_reviews,
    list_brands,
    list_categories,
    list_mount_types,
    search_products,
)
from shop_camera.services.customers import (
    CustomerError,
    add_customer_address,
    authenticate_customer,
    claim_guest_orders_for_customer,
    delete_customer_address,
    get_customer_by_id,
    list_customer_addresses,
    list_customer_orders,
    register_customer,
    set_default_customer_address,
)
from shop_camera.services.orders import (
    OrderError,
    cancel_customer_order,
    create_order,
    get_order_detail,
    is_order_owner_verified,
    lookup_orders,
    mask_phone,
    present_order_for_viewer,
    switch_unpaid_order_payment_method,
)
from shop_camera.services.sepay import build_sepay_payment_context
from shop_camera.services.warranty import (
    SERVICE_TYPE_LABELS,
    TICKET_STATUS_LABELS,
    ServiceTicketError,
    create_service_ticket,
    lookup_service_tickets,
    lookup_warranties,
)

shop_bp = Blueprint("shop", __name__)


def _get_session_cart() -> dict[str, int]:
    return dict(session.get("cart", {}))


def _save_session_cart(cart: dict[str, int]) -> None:
    session["cart"] = cart
    session.modified = True


@shop_bp.route("/")
@shop_bp.route("/products")
def product_list():
    """Trang chủ & Danh mục sản phẩm với bộ lọc đa tiêu chí."""
    q = request.args.get("q", "").strip()
    category_slug = request.args.get("category", "").strip()
    brand_slug = request.args.get("brand", "").strip()
    mount_type = request.args.get("mount", "").strip()
    condition = request.args.get("condition", "").strip()
    origin_type = request.args.get("origin", "").strip()
    has_video = request.args.get("has_video", "").strip() == "1"
    sort = request.args.get("sort", "newest").strip()
    page = request.args.get("page", 1, type=int)

    price_range = request.args.get("price_range", "").strip()
    min_price = None
    max_price = None
    if price_range in ("under_10m", "under_15m"):
        max_price = 15_000_000 if price_range == "under_15m" else 10_000_000
    elif price_range in ("10m_30m", "15m_to_40m"):
        min_price = 15_000_000 if price_range == "15m_to_40m" else 10_000_000
        max_price = 40_000_000 if price_range == "15m_to_40m" else 30_000_000
    elif price_range in ("over_30m", "over_40m"):
        min_price = 40_000_000 if price_range == "over_40m" else 30_000_000

    result = search_products(
        q=q,
        category_slug=category_slug,
        brand_slug=brand_slug,
        mount_type=mount_type,
        condition=condition,
        origin_type=origin_type,
        min_price=min_price,
        max_price=max_price,
        has_video=has_video,
        sort=sort,
        page=page,
        per_page=12,
    )

    return render_template(
        "products.html",
        products=result["items"],
        pagination=result,
        categories=list_categories(),
        brands=list_brands(),
        mounts=list_mount_types(),
        recent_reviews=get_recent_reviews(limit=12),
        filters={
            "q": q,
            "category": category_slug,
            "brand": brand_slug,
            "mount": mount_type,
            "condition": condition,
            "origin": origin_type,
            "has_video": has_video,
            "price_range": price_range,
            "sort": sort,
        },
    )


def _review_eligibility_for_request(
    product_id: int,
    *,
    order_code: str = "",
    verify_phone: str = "",
) -> dict:
    cust_user = session.get("customer_user") or {}
    trusted_codes = list(session.get("recent_orders") or []) + list(session.get("verified_orders") or [])
    return check_review_eligibility(
        product_id,
        customer_id=cust_user.get("id"),
        customer_phone=cust_user.get("phone", ""),
        trusted_codes=trusted_codes,
        order_code=order_code,
        verify_phone=verify_phone,
    )


@shop_bp.route("/products/<int:product_id>")
def product_detail(product_id: int):
    """Trang chi tiết máy ảnh / ống kính, biến thể Kit/Ngàm, Quà tặng, Đánh giá & Tương thích ngàm."""
    detail = get_product_detail(product_id)
    if not detail:
        abort(404, description=f"Không tìm thấy sản phẩm #{product_id}.")

    variants = detail.get("variants") or []
    req_vid = request.args.get("variant_id", type=int)
    selected_variant = next((v for v in variants if v["id"] == req_vid), None)
    if not selected_variant and variants:
        selected_variant = variants[0]

    cart = _get_session_cart()
    active_key = make_cart_key(product_id, selected_variant["id"] if selected_variant else None)
    in_cart = int(cart.get(active_key, cart.get(str(product_id), 0)))
    active_stock = int(selected_variant["stock"] if selected_variant else detail["product"]["stock"])
    max_addable = max(0, active_stock - in_cart)

    cust_user = session.get("customer_user") or {}
    review_eligibility = _review_eligibility_for_request(product_id)
    default_reviewer = (
        review_eligibility.get("customer_name")
        or cust_user.get("full_name", "")
    )
    review_form = ProductReviewForm(reviewer_name=default_reviewer)

    return render_template(
        "product_detail.html",
        product=detail["product"],
        variants=variants,
        selected_variant=selected_variant,
        units=detail.get("units", []),
        images=detail.get("images", []),
        reviews=detail.get("reviews", []),
        compatible=detail.get("compatible", []),
        review_form=review_form,
        review_eligibility=review_eligibility,
        in_cart=in_cart,
        max_addable=max_addable,
    )


@shop_bp.route("/products/<int:product_id>/reviews", methods=["POST"])
def submit_review(product_id: int):
    """Gửi đánh giá 1–5 sao: chỉ cho phép khách có đơn hàng 'Hoàn tất' chứa sản phẩm này."""
    detail = get_product_detail(product_id)
    if not detail:
        abort(404, description="Sản phẩm không tồn tại.")

    form = ProductReviewForm()
    order_code = (form.order_code.data or request.form.get("order_code") or "").strip()
    verify_phone = (form.verify_phone.data or request.form.get("verify_phone") or "").strip()

    elig = _review_eligibility_for_request(
        product_id,
        order_code=order_code,
        verify_phone=verify_phone,
    )
    if not elig.get("allowed"):
        flash(
            elig.get("reason")
            or "Chỉ khách hàng đã mua hàng và hoàn tất đơn mới có thể gửi đánh giá.",
            "warning",
        )
        return redirect(url_for("shop.product_detail", product_id=product_id) + "#reviews")

    if form.validate_on_submit():
        add_product_review(
            product_id=product_id,
            reviewer_name=form.reviewer_name.data or elig.get("customer_name") or "",
            rating=form.rating.data or 5,
            comment=form.comment.data or "",
            order_id=elig.get("order_id"),
            customer_id=elig.get("customer_id"),
        )
        if elig.get("order_code"):
            ver_list = list(session.get("verified_orders") or [])
            if elig["order_code"] not in ver_list:
                ver_list.append(elig["order_code"])
                session["verified_orders"] = ver_list[-10:]
        flash("Cảm ơn bạn đã gửi đánh giá từ đơn hàng đã hoàn tất!", "success")
    else:
        flash("Vui lòng nhập đầy đủ tên và nội dung đánh giá.", "warning")
    return redirect(url_for("shop.product_detail", product_id=product_id) + "#reviews")


@shop_bp.route("/compare")
def compare_page():
    """Trang so sánh thông số tối đa 3 thiết bị song song."""
    compare_ids = session.get("compare", [])
    data = get_compare_products([int(i) for i in compare_ids if str(i).isdigit()])
    return render_template("compare.html", products=data["products"], spec_keys=data["spec_keys"])


@shop_bp.route("/compare/toggle/<int:product_id>", methods=["POST"])
def toggle_compare(product_id: int):
    """Thêm hoặc gỡ sản phẩm khỏi danh sách so sánh (tối đa 3 thiết bị)."""
    compare_ids: list[int] = list(session.get("compare", []))
    if product_id in compare_ids:
        compare_ids.remove(product_id)
        flash("Đã gỡ thiết bị khỏi bảng so sánh.", "info")
    else:
        if len(compare_ids) >= 3:
            flash("Bảng so sánh chỉ hỗ trợ tối đa 3 thiết bị cùng lúc.", "warning")
        else:
            compare_ids.append(product_id)
            flash("Đã thêm thiết bị vào bảng so sánh.", "success")

    session["compare"] = compare_ids
    session.modified = True
    return redirect(request.referrer or url_for("shop.compare_page"))


@shop_bp.route("/cart")
def view_cart():
    """Xem giỏ hàng với giá live từ PostgreSQL và cảnh báo tương thích ngàm."""
    cart_data = get_cart_details(_get_session_cart())
    _save_session_cart(cart_data["updated_session_cart"])
    return render_template("cart.html", cart=cart_data)


@shop_bp.route("/cart/add/<int:product_id>", methods=["POST"])
def add_to_cart(product_id: int):
    """Thêm sản phẩm (hoặc biến thể đã chọn) vào giỏ hàng Session."""
    detail = get_product_detail(product_id)
    if not detail:
        abort(404, description="Sản phẩm không tồn tại.")

    product = detail["product"]
    if product.get("is_contact_only") or int(product.get("price", 0)) <= 0:
        flash(f"'{product['name']}' là hàng Liên hệ báo giá/đặt trước, vui lòng liên hệ trực tiếp cửa hàng.", "info")
        return redirect(url_for("shop.product_detail", product_id=product_id))

    variants = detail.get("variants") or []
    req_vid = request.form.get("variant_id", type=int)
    chosen_variant = next((v for v in variants if v["id"] == req_vid), None)
    if not chosen_variant and variants:
        chosen_variant = variants[0]

    stock = int(chosen_variant["stock"] if chosen_variant else product["stock"])
    label = f" ({chosen_variant['variant_label']})" if chosen_variant else ""
    if stock <= 0:
        flash(f"'{product['name']}{label}' hiện đã hết hàng.", "warning")
        return redirect(request.referrer or url_for("shop.product_list"))

    req_qty = request.form.get("quantity", 1, type=int) or 1
    req_qty = max(1, req_qty)

    cart = _get_session_cart()
    key = make_cart_key(product_id, chosen_variant["id"] if chosen_variant else None)
    current_qty = int(cart.get(key, 0))
    new_qty = min(current_qty + req_qty, stock)
    added = new_qty - current_qty

    if added <= 0:
        flash(
            f"Bạn đã chọn tối đa {stock} chiếc '{product['name']}{label}' hiện có trong kho.",
            "warning",
        )
    else:
        cart[key] = new_qty
        _save_session_cart(cart)
        flash(f"Đã thêm {added} × {product['name']}{label} vào giỏ hàng.", "success")

    intent = (request.form.get("intent") or "cart").strip()
    if intent == "buy_now" and (added > 0 or current_qty > 0):
        return redirect(url_for("shop.checkout"))
    return redirect(request.referrer or url_for("shop.product_list"))


@shop_bp.route("/cart/update/<cart_key>/<action>", methods=["POST"])
def update_cart(cart_key: str, action: str):
    """Cập nhật số lượng trong giỏ hàng (increase, decrease, remove) theo mẫu PRG."""
    cart = _get_session_cart()
    pair = parse_cart_key(cart_key)
    key = make_cart_key(pair[0], pair[1]) if pair else cart_key

    if key in cart and pair:
        pid, vid = pair
        detail = get_product_detail(pid)
        if not detail:
            cart.pop(key, None)
        else:
            product = detail["product"]
            variants = detail.get("variants") or []
            variant = next((v for v in variants if v["id"] == vid), None) if vid else None
            stock = int(variant["stock"] if variant else product["stock"])
            if action == "increase":
                if cart[key] < stock:
                    cart[key] += 1
                else:
                    flash(f"Đã đạt giới hạn tồn kho ({stock} chiếc) cho '{product['name']}'.", "warning")
            elif action == "decrease":
                cart[key] -= 1
                if cart[key] <= 0:
                    cart.pop(key, None)
            elif action == "remove":
                cart.pop(key, None)
                flash(f"Đã xóa '{product['name']}' khỏi giỏ hàng.", "info")
        _save_session_cart(cart)

    return redirect(url_for("shop.view_cart"))


@shop_bp.route("/cart/clear", methods=["POST"])
def clear_cart():
    """Làm trống toàn bộ giỏ hàng."""
    session.pop("cart", None)
    flash("Đã làm trống giỏ hàng.", "info")
    return redirect(url_for("shop.view_cart"))


@shop_bp.route("/checkout", methods=["GET", "POST"])
def checkout():
    """Trang đặt hàng & giao dịch nguyên tử PostgreSQL."""
    raw_cart = _get_session_cart()
    cart_data = get_cart_details(raw_cart)
    if not cart_data["items"]:
        flash("Giỏ hàng đang trống. Vui lòng chọn sản phẩm trước khi đặt hàng.", "warning")
        return redirect(url_for("shop.product_list"))

    form = CheckoutForm()
    customer_user = session.get("customer_user")
    saved_addresses = list_customer_addresses(customer_user["id"]) if customer_user else []

    if request.method == "GET" and customer_user:
        form.customer_name.data = form.customer_name.data or customer_user.get("full_name", "")
        form.phone.data = form.phone.data or customer_user.get("phone", "")
        form.email.data = form.email.data or customer_user.get("email", "")
        if saved_addresses:
            default_addr = saved_addresses[0]
            form.province_name.data = default_addr["province_name"]
            form.ward_name.data = default_addr["ward_name"]
            form.street_address.data = default_addr["street_address"]

    if form.validate_on_submit():
        delivery_method = form.delivery_method.data or "ship"
        province_name = (form.province_name.data or "").strip()
        ward_name = (form.ward_name.data or "").strip()
        street_address = (form.street_address.data or "").strip()

        saved_id_raw = (form.saved_address_id.data or "").strip()
        if delivery_method == "ship" and customer_user and saved_id_raw.isdigit():
            chosen = next((a for a in saved_addresses if a["id"] == int(saved_id_raw)), None)
            if chosen:
                province_name = chosen["province_name"]
                ward_name = chosen["ward_name"]
                street_address = chosen["street_address"]

        if delivery_method == "pickup":
            shipping_address = (
                (form.pickup_branch.data or "").strip()
                or (form.shipping_address.data or "").strip()
                or "77 Nguyễn Huệ, TP. Huế"
            )
            province_name = ""
            ward_name = ""
            street_address = shipping_address
        else:
            if province_name and ward_name and len(street_address) >= 3:
                shipping_address = f"{street_address}, {ward_name}, {province_name}"
            else:
                if not province_name:
                    form.province_name.errors.append("Vui lòng chọn Tỉnh / Thành phố.")
                if not ward_name:
                    form.ward_name.errors.append("Vui lòng chọn Phường / Xã.")
                if len(street_address) < 3:
                    form.street_address.errors.append("Vui lòng nhập số nhà, tên đường cụ thể (tối thiểu 3 ký tự).")
                return render_template("checkout.html", form=form, cart=cart_data, saved_addresses=saved_addresses)

        quantities = {
            item.get("key", item["product"]["id"]): int(item["quantity"])
            for item in cart_data["items"]
        }
        try:
            order = create_order(
                cart_quantities=quantities,
                customer_name=form.customer_name.data or "",
                phone=form.phone.data or "",
                email=form.email.data or "",
                delivery_method=delivery_method,
                shipping_address=shipping_address,
                shipping_province=province_name,
                shipping_ward=ward_name,
                shipping_street=street_address,
                customer_id=customer_user["id"] if customer_user else None,
                payment_method=form.payment_method.data or "cod",
                note=form.note.data or "",
            )
        except OrderError as exc:
            flash(str(exc), "danger")
            return render_template("checkout.html", form=form, cart=cart_data, saved_addresses=saved_addresses)

        session.pop("cart", None)
        recent = list(session.get("recent_orders") or [])
        if order["order_code"] not in recent:
            recent.append(order["order_code"])
        session["recent_orders"] = recent[-10:]
        flash(f"Đặt hàng thành công! Mã đơn hàng của bạn là {order['order_code']}.", "success")
        return redirect(url_for("shop.order_confirmation", order_code=order["order_code"]))

    return render_template("checkout.html", form=form, cart=cart_data, saved_addresses=saved_addresses)


@shop_bp.route("/orders/track")
def track_order():
    """Trang tra cứu & theo dõi trạng thái đơn hàng dành cho khách hàng (che PII khi chưa xác thực)."""
    q = request.args.get("q", "").strip()
    raw_orders = lookup_orders(q) if q else []
    cust_user = session.get("customer_user")
    trusted_codes = list(session.get("recent_orders") or []) + list(session.get("verified_orders") or [])
    orders = [
        present_order_for_viewer(
            o,
            verified=is_order_owner_verified(
                o,
                customer_user=cust_user,
                recent_orders=trusted_codes,
            ),
        )
        for o in raw_orders
    ]
    return render_template("track_order.html", q=q, orders=orders)


@shop_bp.route("/orders/<order_code>/cancel", methods=["POST"])
def cancel_my_order(order_code: str):
    """Khách hàng tự hủy đơn đang 'Chờ xác nhận' với xác thực số điện thoại hoặc tài khoản."""
    confirm_phone = request.form.get("confirm_phone", "").strip()
    customer_user = session.get("customer_user")
    try:
        cancel_customer_order(
            order_code=order_code,
            phone=confirm_phone,
            customer_id=customer_user["id"] if customer_user else None,
        )
        flash(f"Đã hủy đơn {order_code} và hoàn trả tồn kho.", "info")
    except OrderError as exc:
        flash(str(exc), "danger")
    return redirect(url_for("shop.order_confirmation", order_code=order_code))


@shop_bp.route("/account/login", methods=["GET", "POST"])
def account_login():
    """Đăng nhập tài khoản khách hàng."""
    if session.get("customer_user"):
        return redirect(url_for("shop.account_profile"))
    form = CustomerLoginForm()
    if form.validate_on_submit():
        try:
            cust = authenticate_customer(form.identifier.data or "", form.password.data or "")
            claim_guest_orders_for_customer(cust["id"], cust["phone"], cust.get("email", ""))
            session["customer_user"] = {
                "id": cust["id"],
                "full_name": cust["full_name"],
                "phone": cust["phone"],
                "email": cust["email"],
            }
            flash(f"Chào mừng {cust['full_name']} quay lại!", "success")
            next_url = request.args.get("next", "").strip()
            if next_url.startswith("/") and not next_url.startswith("//"):
                return redirect(next_url)
            return redirect(url_for("shop.account_profile"))
        except CustomerError as exc:
            flash(str(exc), "danger")
    return render_template("account/login.html", form=form)


@shop_bp.route("/account/register", methods=["GET", "POST"])
def account_register():
    """Đăng ký tài khoản khách hàng mới."""
    if session.get("customer_user"):
        return redirect(url_for("shop.account_profile"))
    form = CustomerRegisterForm()
    if form.validate_on_submit():
        try:
            cust = register_customer(
                full_name=form.full_name.data or "",
                phone=form.phone.data or "",
                email=form.email.data or "",
                password=form.password.data or "",
            )
            session["customer_user"] = {
                "id": cust["id"],
                "full_name": cust["full_name"],
                "phone": cust["phone"],
                "email": cust["email"],
            }
            flash(f"Tạo tài khoản thành công! Xin chào {cust['full_name']}.", "success")
            return redirect(url_for("shop.account_profile"))
        except CustomerError as exc:
            flash(str(exc), "danger")
    return render_template("account/register.html", form=form)


@shop_bp.route("/account/logout", methods=["POST"])
def account_logout():
    """Đăng xuất tài khoản khách hàng."""
    session.pop("customer_user", None)
    flash("Bạn đã đăng xuất tài khoản khách hàng.", "info")
    return redirect(url_for("shop.product_list"))


@shop_bp.route("/account")
def account_profile():
    """Trang tài khoản khách hàng: Hồ sơ, Sổ địa chỉ hành chính & Đơn hàng đã đặt."""
    cust_sess = session.get("customer_user")
    if not cust_sess:
        flash("Vui lòng đăng nhập để xem đơn hàng và sổ địa chỉ.", "warning")
        return redirect(url_for("shop.account_login", next="/account"))

    customer = get_customer_by_id(cust_sess["id"])
    if not customer:
        session.pop("customer_user", None)
        return redirect(url_for("shop.account_login"))

    claim_guest_orders_for_customer(customer["id"], customer["phone"], customer.get("email", ""))
    orders = list_customer_orders(customer["id"])
    addresses = list_customer_addresses(customer["id"])
    addr_form = CustomerAddressForm(
        recipient_name=customer["full_name"],
        phone=customer["phone"],
    )
    return render_template(
        "account/profile.html",
        customer=customer,
        orders=orders,
        addresses=addresses,
        addr_form=addr_form,
    )


@shop_bp.route("/account/addresses/add", methods=["POST"])
def account_add_address():
    """Thêm địa chỉ giao hàng mới vào sổ địa chỉ khách."""
    cust_sess = session.get("customer_user")
    if not cust_sess:
        return redirect(url_for("shop.account_login", next="/account"))
    form = CustomerAddressForm()
    if form.validate_on_submit():
        try:
            add_customer_address(
                cust_sess["id"],
                recipient_name=form.recipient_name.data or "",
                phone=form.phone.data or "",
                province_name=form.province_name.data or "",
                ward_name=form.ward_name.data or "",
                street_address=form.street_address.data or "",
                is_default=bool(form.is_default.data),
            )
            flash("Đã lưu địa chỉ giao hàng mới.", "success")
        except CustomerError as exc:
            flash(str(exc), "danger")
    else:
        for err_list in form.errors.values():
            for msg in err_list:
                flash(msg, "warning")
    return redirect(url_for("shop.account_profile"))


@shop_bp.route("/account/addresses/<int:addr_id>/default", methods=["POST"])
def account_default_address(addr_id: int):
    """Đặt địa chỉ mặc định."""
    cust_sess = session.get("customer_user")
    if not cust_sess:
        return redirect(url_for("shop.account_login"))
    try:
        set_default_customer_address(cust_sess["id"], addr_id)
        flash("Đã cập nhật địa chỉ mặc định.", "success")
    except CustomerError as exc:
        flash(str(exc), "danger")
    return redirect(url_for("shop.account_profile"))


@shop_bp.route("/account/addresses/<int:addr_id>/delete", methods=["POST"])
def account_delete_address(addr_id: int):
    """Xóa địa chỉ khỏi sổ địa chỉ."""
    cust_sess = session.get("customer_user")
    if not cust_sess:
        return redirect(url_for("shop.account_login"))
    try:
        delete_customer_address(cust_sess["id"], addr_id)
        flash("Đã xóa địa chỉ khỏi sổ địa chỉ.", "info")
    except CustomerError as exc:
        flash(str(exc), "danger")
    return redirect(url_for("shop.account_profile"))


@shop_bp.route("/orders/<order_code>")
def order_confirmation(order_code: str):
    """Trang biên nhận xác nhận đơn hàng cho khách hàng (che PII nếu xem từ trình duyệt lạ)."""
    detail = get_order_detail(order_code=order_code)
    if not detail:
        abort(404, description=f"Không tìm thấy đơn hàng {order_code}.")
    raw_order = detail["order"]
    verify_phone = request.args.get("verify_phone", "").strip()
    cust_user = session.get("customer_user")
    trusted_codes = list(session.get("recent_orders") or []) + list(session.get("verified_orders") or [])
    verified = is_order_owner_verified(
        raw_order,
        customer_user=cust_user,
        recent_orders=trusted_codes,
        verify_phone=verify_phone,
    )
    if verify_phone:
        if verified:
            ver_list = list(session.get("verified_orders") or [])
            if raw_order["order_code"] not in ver_list:
                ver_list.append(raw_order["order_code"])
                session["verified_orders"] = ver_list[-10:]
        else:
            flash("Số điện thoại / 4 số cuối xác thực chưa khớp với đơn hàng này.", "warning")

    sepay_ctx = build_sepay_payment_context(
        raw_order,
        request_base_url=request.url_root.rstrip("/"),
    )
    order_view = present_order_for_viewer(raw_order, verified=verified)
    return render_template(
        "order_success.html",
        order=order_view,
        is_verified=verified,
        masked_phone_hint=mask_phone(raw_order.get("phone")),
        items=detail["items"],
        history=detail["history"],
        warranties=detail["warranties"],
        sepay=sepay_ctx,
    )


@shop_bp.route("/orders/<order_code>/payment-method", methods=["POST"])
def switch_payment_method(order_code: str):
    """Cho phép khách chuyển đổi qua lại COD <-> Chuyển khoản khi đơn còn Chờ xác nhận và chưa thanh toán."""
    new_method = (request.form.get("new_payment_method") or "").strip()
    confirm_phone = (request.form.get("confirm_phone") or "").strip()
    cust_user = session.get("customer_user")
    trusted_codes = list(session.get("recent_orders") or []) + list(session.get("verified_orders") or [])
    try:
        updated = switch_unpaid_order_payment_method(
            order_code=order_code,
            new_payment_method=new_method,
            phone=confirm_phone,
            customer_id=cust_user["id"] if cust_user else None,
            trusted_session=order_code.strip().upper() in trusted_codes,
        )
        lbl = "Thanh toán khi nhận hàng (COD)" if updated["payment_method"] == "cod" else "Chuyển khoản / Quét QR SePay"
        flash(f"Đã chuyển phương thức thanh toán đơn {updated['order_code']} sang {lbl}.", "success")
    except OrderError as exc:
        flash(str(exc), "danger")
    return redirect(url_for("shop.order_confirmation", order_code=order_code))


@shop_bp.route("/payments/sepay/return")
def sepay_return():
    """Trang khách quay về từ cổng SePay; trạng thái chính thức chỉ chốt qua IPN."""
    order_code = (request.args.get("order") or "").strip().upper()
    status = (request.args.get("status") or "").strip().lower()
    if status == "success":
        flash(
            "Giao dịch tại SePay đã hoàn tất gửi lệnh. Hệ thống đang đồng bộ xác nhận tự động qua IPN (hoặc kiểm tra trạng thái đơn ngay bên dưới).",
            "success",
        )
    elif status == "cancel":
        flash("Bạn đã huỷ thao tác thanh toán tại cổng SePay.", "warning")
    else:
        flash(
            "Thanh toán trực tuyến chưa hoàn thành hoặc bị gián đoạn. Bạn có thể thử lại hoặc chuyển khoản thủ công theo mã đơn.",
            "danger",
        )
    if order_code:
        return redirect(url_for("shop.order_confirmation", order_code=order_code))
    return redirect(url_for("shop.track_order"))


@shop_bp.route("/warranty")
def warranty_lookup():
    """Trang Tra cứu Bảo hành & Tiến độ Phiếu Sửa chữa / Đặt lịch RMA."""
    q = request.args.get("q", "").strip()
    tab = request.args.get("tab", "lookup").strip()
    results = lookup_warranties(q) if q else []
    tickets = lookup_service_tickets(q) if q else []
    return render_template(
        "warranty.html",
        q=q,
        tab=tab,
        results=results,
        tickets=tickets,
        ticket_form=ServiceTicketForm(),
        status_labels=TICKET_STATUS_LABELS,
        service_labels=SERVICE_TYPE_LABELS,
    )


@shop_bp.route("/warranty/ticket", methods=["POST"])
def book_service_ticket():
    """Khách hàng đặt lịch vệ sinh cảm biến / bảo hành 1 đổi 1 / sửa chữa (RMA)."""
    form = ServiceTicketForm()
    if form.validate_on_submit():
        try:
            ticket = create_service_ticket(
                customer_name=form.customer_name.data or "",
                customer_phone=form.customer_phone.data or "",
                device_name=form.device_name.data or "",
                serial_number=form.serial_number.data or "",
                service_type=form.service_type.data or "cleaning_calibration",
                shutter_count=form.shutter_count.data,
                received_accessories=form.received_accessories.data or "",
                issue_description=form.issue_description.data or "",
            )
            flash(
                f"Đã tiếp nhận yêu cầu! Mã phiếu RMA của bạn là {ticket['ticket_code']}.",
                "success",
            )
            return redirect(url_for("shop.warranty_lookup", q=ticket["ticket_code"], tab="lookup"))
        except ServiceTicketError as exc:
            flash(str(exc), "danger")

    return render_template(
        "warranty.html",
        q="",
        tab="booking",
        results=[],
        tickets=[],
        ticket_form=form,
    )
