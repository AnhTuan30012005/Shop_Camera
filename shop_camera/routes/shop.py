"""Blueprint giao diện khách hàng: Catalog, Biến thể, Chi tiết, So sánh, Giỏ hàng, Đặt hàng, Bảo hành & RMA."""

from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for

from shop_camera.forms import CheckoutForm, ProductReviewForm, ServiceTicketForm
from shop_camera.services.cart import get_cart_details, make_cart_key, parse_cart_key
from shop_camera.services.catalog import (
    add_product_review,
    get_compare_products,
    get_product_detail,
    get_recent_reviews,
    list_brands,
    list_categories,
    list_mount_types,
    search_products,
)
from shop_camera.services.orders import OrderError, create_order, get_order_detail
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
        recent_reviews=get_recent_reviews(limit=4),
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

    return render_template(
        "product_detail.html",
        product=detail["product"],
        variants=variants,
        selected_variant=selected_variant,
        units=detail.get("units", []),
        images=detail.get("images", []),
        reviews=detail.get("reviews", []),
        compatible=detail.get("compatible", []),
        review_form=ProductReviewForm(),
        in_cart=in_cart,
        max_addable=max_addable,
    )


@shop_bp.route("/products/<int:product_id>/reviews", methods=["POST"])
def submit_review(product_id: int):
    """Gửi đánh giá 1–5 sao cho sản phẩm theo mô hình PRG."""
    detail = get_product_detail(product_id)
    if not detail:
        abort(404, description="Sản phẩm không tồn tại.")

    form = ProductReviewForm()
    if form.validate_on_submit():
        add_product_review(
            product_id=product_id,
            reviewer_name=form.reviewer_name.data or "",
            rating=form.rating.data or 5,
            comment=form.comment.data or "",
        )
        flash("Cảm ơn bạn đã gửi đánh giá thiết bị!", "success")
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
    if form.validate_on_submit():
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
                delivery_method=form.delivery_method.data or "ship",
                shipping_address=form.shipping_address.data or "",
                payment_method=form.payment_method.data or "cod",
                note=form.note.data or "",
            )
        except OrderError as exc:
            flash(str(exc), "danger")
            return render_template("checkout.html", form=form, cart=cart_data)

        session.pop("cart", None)
        flash(f"Đặt hàng thành công! Mã đơn hàng của bạn là {order['order_code']}.", "success")
        return redirect(url_for("shop.order_confirmation", order_code=order["order_code"]))

    return render_template("checkout.html", form=form, cart=cart_data)


@shop_bp.route("/orders/<order_code>")
def order_confirmation(order_code: str):
    """Trang biên nhận xác nhận đơn hàng cho khách hàng."""
    detail = get_order_detail(order_code=order_code)
    if not detail:
        abort(404, description=f"Không tìm thấy đơn hàng {order_code}.")
    return render_template(
        "order_success.html",
        order=detail["order"],
        items=detail["items"],
        history=detail["history"],
        warranties=detail["warranties"],
    )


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
