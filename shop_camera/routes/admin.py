"""Blueprint Quản trị viên (Admin Portal): Xác thực, Dashboard, CRUD Sản phẩm/Serial/Hãng/Danh mục, Đơn hàng."""

from functools import wraps

from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for

from shop_camera.forms import (
    AdminLoginForm,
    BrandForm,
    CategoryForm,
    ProductForm,
    ProductUnitForm,
)
from shop_camera.services.admin import (
    AdminBusinessError,
    add_product_unit,
    create_brand,
    create_category,
    create_product,
    delete_brand,
    delete_category,
    delete_product,
    get_dashboard_metrics,
    save_uploaded_image,
    update_product,
    verify_admin_credentials,
)
from shop_camera.services.catalog import (
    get_product_detail,
    list_brands,
    list_categories,
    search_products,
)
from shop_camera.services.orders import (
    OrderError,
    get_order_detail,
    list_orders,
    transition_order_status,
)

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


def admin_required(view):
    """Decorator bảo vệ toàn bộ route quản trị."""

    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("admin_user"):
            flash("Vui lòng đăng nhập tài khoản Quản trị viên.", "warning")
            return redirect(url_for("admin.login", next=request.path))
        return view(*args, **kwargs)

    return wrapped


@admin_bp.route("/login", methods=["GET", "POST"])
def login():
    """Đăng nhập khu vực Quản trị."""
    if session.get("admin_user"):
        return redirect(url_for("admin.dashboard"))

    form = AdminLoginForm()
    if form.validate_on_submit():
        user = verify_admin_credentials(form.username.data or "", form.password.data or "")
        if user:
            session["admin_user"] = {
                "id": user["id"],
                "username": user["username"],
                "full_name": user["full_name"],
                "role": user["role"],
            }
            flash(f"Xin chào, {user['full_name']}!", "success")
            next_url = request.args.get("next") or url_for("admin.dashboard")
            return redirect(next_url)
        flash("Tên đăng nhập hoặc mật khẩu không chính xác.", "danger")

    return render_template("admin/login.html", form=form)


@admin_bp.route("/logout", methods=["POST"])
def logout():
    """Đăng xuất Quản trị viên."""
    session.pop("admin_user", None)
    flash("Đã đăng xuất khỏi khu vực Quản trị.", "info")
    return redirect(url_for("shop.product_list"))


@admin_bp.route("/")
@admin_bp.route("/dashboard")
@admin_required
def dashboard():
    """Tổng quan quản trị: thống kê động, biểu đồ doanh thu 7 ngày, hàng tồn thấp."""
    metrics = get_dashboard_metrics()
    return render_template("admin/dashboard.html", **metrics)


@admin_bp.route("/products")
@admin_required
def products():
    """Quản lý danh sách sản phẩm phân trang 8 sản phẩm/trang."""
    page = request.args.get("page", 1, type=int)
    q = request.args.get("q", "").strip()
    brand_slug = request.args.get("brand", "").strip()
    category_slug = request.args.get("category", "").strip()
    condition = request.args.get("condition", "").strip()
    stock_filter = request.args.get("stock_filter", "all").strip()

    result = search_products(
        q=q,
        brand_slug=brand_slug,
        category_slug=category_slug,
        condition=condition,
        stock_filter=stock_filter,
        page=page,
        per_page=8,
        active_only=False,
    )

    return render_template(
        "admin/products.html",
        products=result["items"],
        pagination=result,
        brands=list_brands(),
        categories=list_categories(),
        filters={
            "q": q,
            "brand": brand_slug,
            "category": category_slug,
            "condition": condition,
            "stock_filter": stock_filter,
        },
    )


def _populate_product_choices(form: ProductForm) -> None:
    form.brand_id.choices = [(b["id"], b["name"]) for b in list_brands()]
    form.category_id.choices = [(c["id"], c["name"]) for c in list_categories()]


@admin_bp.route("/products/new", methods=["GET", "POST"])
@admin_required
def add_product():
    """Thêm mới sản phẩm máy ảnh / ống kính / phụ kiện."""
    form = ProductForm()
    _populate_product_choices(form)

    if form.validate_on_submit():
        try:
            image_filename = save_uploaded_image(form.image.data)
            pid = create_product(
                {
                    "sku": form.sku.data,
                    "name": form.name.data,
                    "brand_id": form.brand_id.data,
                    "category_id": form.category_id.data,
                    "product_type": form.product_type.data,
                    "condition": form.condition.data,
                    "condition_percent": form.condition_percent.data,
                    "mount_type": form.mount_type.data,
                    "price": form.price.data,
                    "original_price": form.original_price.data,
                    "stock": form.stock.data,
                    "warranty_months": form.warranty_months.data,
                    "specs": form.specs_json.data,
                    "description": form.description.data or "",
                    "image_filename": image_filename,
                    "serial_number": form.serial_number.data,
                    "shutter_count": form.shutter_count.data,
                    "cosmetic_note": form.cosmetic_note.data or "",
                }
            )
            flash(f"Đã thêm sản phẩm mới (#{pid}) thành công!", "success")
            return redirect(url_for("admin.products"))
        except AdminBusinessError as exc:
            flash(str(exc), "danger")

    return render_template("admin/product_form.html", form=form, is_edit=False, product=None)


@admin_bp.route("/products/<int:product_id>/edit", methods=["GET", "POST"])
@admin_required
def edit_product(product_id: int):
    """Chỉnh sửa thông tin sản phẩm & quản lý danh sách Serial Number."""
    import json

    detail = get_product_detail(product_id)
    if not detail:
        abort(404)

    product = detail["product"]
    form = ProductForm(data=product)
    _populate_product_choices(form)
    unit_form = ProductUnitForm()

    if request.method == "GET":
        form.specs_json.data = json.dumps(product.get("specs") or {}, ensure_ascii=False, indent=2)

    if form.validate_on_submit():
        try:
            image_filename = save_uploaded_image(form.image.data)
            update_product(
                product_id,
                {
                    "sku": form.sku.data,
                    "name": form.name.data,
                    "brand_id": form.brand_id.data,
                    "category_id": form.category_id.data,
                    "product_type": form.product_type.data,
                    "condition": form.condition.data,
                    "condition_percent": form.condition_percent.data,
                    "mount_type": form.mount_type.data,
                    "price": form.price.data,
                    "original_price": form.original_price.data,
                    "stock": form.stock.data,
                    "warranty_months": form.warranty_months.data,
                    "specs": form.specs_json.data,
                    "description": form.description.data or "",
                    "image_filename": image_filename,
                },
            )
            flash(f"Đã cập nhật '{form.name.data}' thành công!", "success")
            return redirect(url_for("admin.edit_product", product_id=product_id))
        except AdminBusinessError as exc:
            flash(str(exc), "danger")

    return render_template(
        "admin/product_form.html",
        form=form,
        unit_form=unit_form,
        is_edit=True,
        product=product,
        units=detail["units"],
    )


@admin_bp.route("/products/<int:product_id>/units", methods=["POST"])
@admin_required
def add_unit(product_id: int):
    """Thêm mã Serial & số Shot cho máy cũ/mới."""
    form = ProductUnitForm()
    if form.validate_on_submit():
        try:
            add_product_unit(
                product_id=product_id,
                serial_number=form.serial_number.data or "",
                shutter_count=form.shutter_count.data,
                cosmetic_note=form.cosmetic_note.data or "",
            )
            flash("Đã thêm Serial mới và cộng +1 vào tồn kho!", "success")
        except AdminBusinessError as exc:
            flash(str(exc), "danger")
    else:
        flash("Số Serial không hợp lệ.", "danger")
    return redirect(url_for("admin.edit_product", product_id=product_id))


@admin_bp.route("/products/<int:product_id>/delete", methods=["POST"])
@admin_required
def remove_product(product_id: int):
    """Xóa sản phẩm (bị chặn nếu đã có trong đơn hàng)."""
    try:
        delete_product(product_id)
        flash("Đã xóa sản phẩm khỏi hệ thống.", "success")
    except AdminBusinessError as exc:
        flash(str(exc), "danger")
    return redirect(url_for("admin.products"))


@admin_bp.route("/brands", methods=["GET", "POST"])
@admin_required
def brands():
    """Quản lý Hãng sản xuất."""
    form = BrandForm()
    if form.validate_on_submit():
        try:
            create_brand(
                form.name.data or "",
                country=form.country.data or "",
                description=form.description.data or "",
            )
            flash(f"Đã thêm hãng '{form.name.data}'.", "success")
            return redirect(url_for("admin.brands"))
        except AdminBusinessError as exc:
            flash(str(exc), "danger")

    return render_template("admin/brands.html", brands=list_brands(), form=form)


@admin_bp.route("/brands/<int:brand_id>/delete", methods=["POST"])
@admin_required
def remove_brand(brand_id: int):
    """Xóa hãng (bị chặn nếu còn sản phẩm)."""
    try:
        delete_brand(brand_id)
        flash("Đã xóa hãng sản xuất.", "success")
    except AdminBusinessError as exc:
        flash(str(exc), "danger")
    return redirect(url_for("admin.brands"))


@admin_bp.route("/categories", methods=["GET", "POST"])
@admin_required
def categories():
    """Quản lý Danh mục sản phẩm."""
    form = CategoryForm()
    if form.validate_on_submit():
        try:
            create_category(form.name.data or "", description=form.description.data or "")
            flash(f"Đã thêm danh mục '{form.name.data}'.", "success")
            return redirect(url_for("admin.categories"))
        except AdminBusinessError as exc:
            flash(str(exc), "danger")

    return render_template("admin/categories.html", categories=list_categories(), form=form)


@admin_bp.route("/categories/<int:category_id>/delete", methods=["POST"])
@admin_required
def remove_category(category_id: int):
    """Xóa danh mục (bị chặn nếu còn sản phẩm)."""
    try:
        delete_category(category_id)
        flash("Đã xóa danh mục.", "success")
    except AdminBusinessError as exc:
        flash(str(exc), "danger")
    return redirect(url_for("admin.categories"))


@admin_bp.route("/orders")
@admin_required
def orders():
    """Danh sách đơn hàng lọc theo tab trạng thái và từ khóa."""
    status_tab = request.args.get("status", "all")
    q = request.args.get("q", "").strip()
    page = request.args.get("page", 1, type=int)

    result = list_orders(status_tab=status_tab, q=q, page=page, per_page=10)
    return render_template(
        "admin/orders.html",
        orders=result["items"],
        pagination=result,
        status_tab=status_tab,
        q=q,
        status_counts=result["status_counts"],
        total_all=result["total_all"],
        filtered_count=result["filtered_count"],
        filtered_value=result["filtered_value"],
    )


@admin_bp.route("/orders/<int:order_id>", methods=["GET", "POST"])
@admin_required
def order_detail(order_id: int):
    """Chi tiết đơn hàng, chuyển máy trạng thái, hoàn kho và cấp bảo hành."""
    detail = get_order_detail(order_id=order_id)
    if not detail:
        abort(404)

    if request.method == "POST":
        new_status = request.form.get("new_status", "").strip()
        note = request.form.get("note", "").strip()
        admin_user = session.get("admin_user", {}).get("username", "admin")
        try:
            transition_order_status(
                order_id=order_id,
                new_status=new_status,
                note=note,
                changed_by=admin_user,
            )
            flash(f"Đã chuyển đơn #{order_id} sang trạng thái '{new_status}'.", "success")
        except OrderError as exc:
            flash(str(exc), "danger")
        return redirect(url_for("admin.order_detail", order_id=order_id))

    return render_template(
        "admin/order_detail.html",
        order=detail["order"],
        items=detail["items"],
        history=detail["history"],
        warranties=detail["warranties"],
        allowed_next=detail["allowed_next"],
    )
