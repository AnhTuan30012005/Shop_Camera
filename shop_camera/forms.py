"""Biểu mẫu Flask-WTF và kiểm tra hợp lệ dữ liệu đầu vào cho Shop_Camera."""

from flask_wtf import FlaskForm
from flask_wtf.file import FileAllowed, FileField
from wtforms import (
    BooleanField,
    IntegerField,
    PasswordField,
    RadioField,
    SelectField,
    StringField,
    SubmitField,
    TextAreaField,
)
from wtforms.validators import DataRequired, Email, EqualTo, Length, NumberRange, Optional, Regexp


class CheckoutForm(FlaskForm):
    """Biểu mẫu đặt hàng phía khách hàng."""

    customer_name = StringField(
        "Họ và tên người nhận *",
        validators=[DataRequired(message="Vui lòng nhập họ tên."), Length(max=100)],
    )
    phone = StringField(
        "Số điện thoại *",
        validators=[
            DataRequired(message="Vui lòng nhập số điện thoại."),
            Regexp(r"^0\d{9}$", message="Số điện thoại phải gồm 10 chữ số và bắt đầu bằng số 0."),
        ],
    )
    email = StringField(
        "Email nhận thông báo & bảo hành",
        validators=[Optional(), Email(message="Email không đúng định dạng."), Length(max=120)],
    )
    delivery_method = RadioField(
        "Hình thức nhận máy *",
        choices=[
            ("ship", "Giao hàng tận nơi (Bảo hiểm 100% giá trị)"),
            ("pickup", "Nhận & test máy trực tiếp tại cửa hàng (Miễn phí)"),
        ],
        default="ship",
        validators=[DataRequired()],
    )
    province_code = StringField(
        "Mã tỉnh / thành phố",
        validators=[Optional(), Length(max=20)],
    )
    province_name = StringField(
        "Tỉnh / Thành phố *",
        validators=[Optional(), Length(max=100)],
    )
    ward_name = StringField(
        "Phường / Xã *",
        validators=[Optional(), Length(max=100)],
    )
    street_address = StringField(
        "Số nhà, tên đường *",
        validators=[Optional(), Length(max=200)],
    )
    pickup_branch = SelectField(
        "Chi nhánh nhận máy *",
        choices=[
            ("77 Nguyễn Huệ, TP. Huế", "Showroom Huế · 77 Nguyễn Huệ, TP. Huế"),
            ("128 Lê Thị Riêng, Q.1, TP. HCM", "Showroom TP. HCM · 128 Lê Thị Riêng, Quận 1"),
        ],
        default="77 Nguyễn Huệ, TP. Huế",
        validators=[Optional()],
    )
    saved_address_id = StringField(
        "Địa chỉ đã lưu",
        validators=[Optional(), Length(max=20)],
    )
    shipping_address = StringField(
        "Địa chỉ giao hàng",
        validators=[Optional(), Length(max=255)],
    )
    payment_method = RadioField(
        "Phương thức thanh toán *",
        choices=[
            ("cod", "Thanh toán khi nhận hàng (COD)"),
            ("bank_transfer", "Chuyển khoản ngân hàng trước"),
            ("deposit_store", "Đặt cọc 10% giữ máy tại shop"),
        ],
        default="cod",
        validators=[DataRequired()],
    )
    note = TextAreaField(
        "Ghi chú thêm",
        validators=[Optional(), Length(max=500)],
    )
    submit = SubmitField("Xác nhận đặt hàng")


class AdminLoginForm(FlaskForm):
    """Biểu mẫu đăng nhập trang Quản trị."""

    username = StringField(
        "Tên đăng nhập",
        validators=[DataRequired(message="Vui lòng nhập tên đăng nhập."), Length(max=50)],
    )
    password = PasswordField(
        "Mật khẩu",
        validators=[DataRequired(message="Vui lòng nhập mật khẩu.")],
    )
    submit = SubmitField("Đăng nhập Quản trị")


class ProductForm(FlaskForm):
    """Biểu mẫu thêm / chỉnh sửa sản phẩm máy ảnh, ống kính, phụ kiện."""

    sku = StringField(
        "Mã SKU *",
        validators=[DataRequired(message="Vui lòng nhập mã SKU."), Length(max=50)],
    )
    name = StringField(
        "Tên sản phẩm *",
        validators=[DataRequired(message="Vui lòng nhập tên sản phẩm."), Length(max=200)],
    )
    brand_id = SelectField(
        "Hãng sản xuất *",
        coerce=int,
        validators=[DataRequired(message="Vui lòng chọn hãng sản xuất.")],
    )
    category_id = SelectField(
        "Danh mục *",
        coerce=int,
        validators=[DataRequired(message="Vui lòng chọn danh mục.")],
    )
    product_type = SelectField(
        "Loại thiết bị *",
        choices=[
            ("body", "Thân máy (Body)"),
            ("lens", "Ống kính (Lens)"),
            ("combo", "Bộ Combo Kit"),
            ("drone", "Flycam / Drone"),
            ("action_cam", "Action Camera"),
            ("gimbal", "Gimbal chống rung"),
            ("skin", "Skin dán máy 3M"),
            ("accessory", "Phụ kiện"),
        ],
        validators=[DataRequired()],
    )
    condition = SelectField(
        "Tình trạng *",
        choices=[("new", "Mới 100% (New)"), ("used", "Đã qua sử dụng (Used)")],
        validators=[DataRequired()],
    )
    condition_percent = IntegerField(
        "Độ mới ngoại hình (%) *",
        default=100,
        validators=[NumberRange(min=50, max=100, message="Độ mới phải từ 50% đến 100%.")],
    )
    origin_type = SelectField(
        "Nguồn gốc & Bao test *",
        choices=[
            ("official_new", "Chính hãng mới (Bao test 15 ngày)"),
            ("imported_new", "Nhập khẩu mới (Bao test 30 ngày)"),
            ("used", "Đã qua sử dụng (Bao test 30 ngày · 100k–200k shot)"),
        ],
        default="official_new",
    )
    mount_type = SelectField(
        "Chuẩn ngàm (Mount) *",
        choices=[
            ("Sony E", "Sony E"),
            ("Canon RF", "Canon RF"),
            ("Canon EF", "Canon EF"),
            ("Fujifilm X", "Fujifilm X"),
            ("Nikon Z", "Nikon Z"),
            ("L-Mount", "L-Mount"),
            ("Micro Four Thirds", "Micro Four Thirds"),
            ("Universal", "Dùng chung (Universal / Phụ kiện)"),
        ],
        validators=[DataRequired()],
    )
    price = IntegerField(
        "Giá bán (VNĐ · 0 nếu Liên hệ báo giá) *",
        default=0,
        validators=[
            NumberRange(min=0, message="Giá bán không được âm."),
        ],
    )
    is_contact_only = BooleanField("Sản phẩm giá Liên hệ đặt hàng (ẩn nút Mua)")
    original_price = IntegerField(
        "Giá niêm yết (VNĐ)",
        validators=[Optional(), NumberRange(min=0, message="Giá niêm yết không được âm.")],
    )
    stock = IntegerField(
        "Số lượng tồn kho *",
        default=1,
        validators=[NumberRange(min=0, message="Tồn kho không được âm.")],
    )
    warranty_months = IntegerField(
        "Thời hạn bảo hành (tháng) *",
        default=12,
        validators=[NumberRange(min=0, max=60, message="Bảo hành từ 0 đến 60 tháng.")],
    )
    test_days = IntegerField(
        "Số ngày bao test 1 đổi 1",
        default=15,
        validators=[NumberRange(min=0, max=60, message="Bao test từ 0 đến 60 ngày.")],
    )
    specs_json = TextAreaField(
        "Thông số kỹ thuật (JSON)",
        default='{"sensor": "", "iso": "", "weight_g": 0}',
        validators=[Optional()],
    )
    gifts_json = TextAreaField(
        "Quà tặng kèm (JSON hoặc mỗi dòng 1 quà)",
        default="[]",
        validators=[Optional()],
    )
    description = TextAreaField("Mô tả chi tiết", validators=[Optional()])
    video_url = StringField(
        "Link Video YouTube/Preview",
        validators=[Optional(), Length(max=500)],
    )
    image = FileField(
        "Ảnh đại diện sản phẩm",
        validators=[
            Optional(),
            FileAllowed(["jpg", "jpeg", "png", "webp"], "Chỉ chấp nhận ảnh JPG, PNG, WEBP."),
        ],
    )
    serial_number = StringField(
        "Số Serial đầu tiên (tùy chọn cho máy mới / nên nhập cho máy cũ)",
        validators=[Optional(), Length(max=80)],
    )
    shutter_count = IntegerField(
        "Số Shot (Shutter Count)",
        validators=[Optional(), NumberRange(min=0, message="Số shot không âm.")],
    )
    cosmetic_note = StringField(
        "Ghi chú ngoại hình máy",
        validators=[Optional(), Length(max=255)],
    )
    submit = SubmitField("Lưu sản phẩm")


class ProductUnitForm(FlaskForm):
    """Thêm mã Serial & số shot mới cho một sản phẩm."""

    serial_number = StringField(
        "Số Serial *",
        validators=[DataRequired(message="Vui lòng nhập số Serial."), Length(max=80)],
    )
    shutter_count = IntegerField(
        "Số Shot (để trống nếu là Lens/Phụ kiện)",
        validators=[Optional(), NumberRange(min=0)],
    )
    cosmetic_note = StringField("Ghi chú tình trạng", validators=[Optional(), Length(max=255)])
    submit = SubmitField("+ Thêm Serial vào kho")


class BrandForm(FlaskForm):
    """Biểu mẫu thêm hãng sản xuất."""

    name = StringField(
        "Tên hãng *",
        validators=[DataRequired(message="Vui lòng nhập tên hãng."), Length(max=80)],
    )
    country = StringField("Quốc gia", validators=[Optional(), Length(max=60)])
    description = TextAreaField("Mô tả", validators=[Optional(), Length(max=255)])
    submit = SubmitField("+ Thêm hãng")


class CategoryForm(FlaskForm):
    """Biểu mẫu thêm danh mục sản phẩm."""

    name = StringField(
        "Tên danh mục *",
        validators=[DataRequired(message="Vui lòng nhập tên danh mục."), Length(max=80)],
    )
    description = TextAreaField("Mô tả", validators=[Optional(), Length(max=255)])
    submit = SubmitField("+ Thêm danh mục")


class ProductVariantForm(FlaskForm):
    """Thêm biến thể phiên bản Kit / Ngàm / Skin 3M cho sản phẩm."""

    sku = StringField(
        "Mã SKU biến thể *",
        validators=[DataRequired(message="Vui lòng nhập SKU biến thể."), Length(max=60)],
    )
    variant_label = StringField(
        "Tên phiên bản / Màu / Kit *",
        validators=[DataRequired(message="Vui lòng nhập tên phiên bản."), Length(max=120)],
    )
    mount_code = StringField("Ngàm (nếu có)", validators=[Optional(), Length(max=40)])
    price = IntegerField("Giá bán (VNĐ) *", validators=[NumberRange(min=0)])
    stock = IntegerField("Tồn kho *", default=1, validators=[NumberRange(min=0)])
    submit = SubmitField("+ Thêm biến thể")


class ProductReviewForm(FlaskForm):
    """Biểu mẫu đánh giá sản phẩm từ khách hàng đã mua hàng thành công."""

    order_code = StringField(
        "Mã đơn hàng đã hoàn tất",
        validators=[Optional(), Length(max=32)],
    )
    verify_phone = StringField(
        "Số điện thoại đặt hàng",
        validators=[Optional(), Length(max=15)],
    )
    reviewer_name = StringField(
        "Tên của bạn *",
        validators=[DataRequired(message="Vui lòng nhập tên hiển thị."), Length(max=100)],
    )
    rating = SelectField(
        "Số sao đánh giá *",
        coerce=int,
        choices=[
            (5, "5 sao · Rất hài lòng"),
            (4, "4 sao · Tốt"),
            (3, "3 sao · Ổn"),
            (2, "2 sao · Chưa ưng ý"),
            (1, "1 sao · Kém"),
        ],
        default=5,
    )
    comment = TextAreaField(
        "Nhận xét thực tế *",
        validators=[DataRequired(message="Vui lòng viết nhận xét ngắn."), Length(max=600)],
    )
    submit = SubmitField("Gửi đánh giá")


class ServiceTicketForm(FlaskForm):
    """Biểu mẫu đặt lịch sửa chữa / vệ sinh cảm biến / đổi bảo hành RMA."""

    customer_name = StringField(
        "Họ và tên khách hàng *",
        validators=[DataRequired(message="Vui lòng nhập họ tên."), Length(max=100)],
    )
    customer_phone = StringField(
        "Số điện thoại liên hệ *",
        validators=[
            DataRequired(message="Vui lòng nhập số điện thoại."),
            Regexp(r"^0\d{9}$", message="SĐT phải gồm 10 chữ số bắt đầu bằng 0."),
        ],
    )
    device_name = StringField(
        "Tên máy ảnh / ống kính / thiết bị *",
        validators=[DataRequired(message="Vui lòng nhập tên thiết bị."), Length(max=200)],
    )
    serial_number = StringField(
        "Số Serial (nếu có)",
        validators=[Optional(), Length(max=80)],
    )
    service_type = SelectField(
        "Loại dịch vụ *",
        choices=[
            ("cleaning_calibration", "Vệ sinh cảm biến & cân nét miễn phí"),
            ("warranty_swap", "Bao test / Bảo hành 1 đổi 1"),
            ("manufacturer_warranty", "Bảo hành chính hãng định kỳ"),
            ("paid_repair", "Sửa chữa dịch vụ / Thay linh kiện"),
        ],
        default="cleaning_calibration",
    )
    shutter_count = IntegerField(
        "Số shot hiện tại (nếu biết)",
        validators=[Optional(), NumberRange(min=0)],
    )
    received_accessories = StringField(
        "Phụ kiện mang kèm (VD: Pin, thẻ nhớ, túi...)",
        validators=[Optional(), Length(max=255)],
    )
    issue_description = TextAreaField(
        "Mô tả tình trạng lỗi / yêu cầu kỹ thuật *",
        validators=[DataRequired(message="Vui lòng mô tả tình trạng hoặc yêu cầu."), Length(max=1000)],
    )
    submit = SubmitField("Đặt lịch & Nhận mã phiếu RMA")


class CustomerRegisterForm(FlaskForm):
    """Biểu mẫu đăng ký tài khoản khách hàng."""

    full_name = StringField(
        "Họ và tên *",
        validators=[DataRequired(message="Vui lòng nhập họ tên."), Length(max=100)],
    )
    phone = StringField(
        "Số điện thoại *",
        validators=[
            DataRequired(message="Vui lòng nhập số điện thoại."),
            Regexp(r"^0\d{9}$", message="SĐT phải gồm 10 chữ số bắt đầu bằng 0."),
        ],
    )
    email = StringField(
        "Email *",
        validators=[DataRequired(message="Vui lòng nhập email."), Email(message="Email không hợp lệ."), Length(max=120)],
    )
    password = PasswordField(
        "Mật khẩu *",
        validators=[DataRequired(message="Vui lòng nhập mật khẩu."), Length(min=6, max=64, message="Mật khẩu tối thiểu 6 ký tự.")],
    )
    confirm_password = PasswordField(
        "Nhập lại mật khẩu *",
        validators=[DataRequired(message="Vui lòng xác nhận mật khẩu."), EqualTo("password", message="Mật khẩu nhập lại chưa khớp.")],
    )
    submit = SubmitField("Đăng ký tài khoản")


class CustomerLoginForm(FlaskForm):
    """Biểu mẫu đăng nhập tài khoản khách hàng."""

    identifier = StringField(
        "Số điện thoại hoặc Email *",
        validators=[DataRequired(message="Vui lòng nhập SĐT hoặc Email."), Length(max=120)],
    )
    password = PasswordField(
        "Mật khẩu *",
        validators=[DataRequired(message="Vui lòng nhập mật khẩu.")],
    )
    submit = SubmitField("Đăng nhập")


class CustomerAddressForm(FlaskForm):
    """Biểu mẫu thêm địa chỉ hành chính giao hàng trong sổ địa chỉ khách."""

    recipient_name = StringField(
        "Tên người nhận *",
        validators=[DataRequired(message="Vui lòng nhập tên người nhận."), Length(max=100)],
    )
    phone = StringField(
        "SĐT người nhận *",
        validators=[
            DataRequired(message="Vui lòng nhập số điện thoại."),
            Regexp(r"^0\d{9}$", message="SĐT phải gồm 10 chữ số bắt đầu bằng 0."),
        ],
    )
    province_name = StringField(
        "Tỉnh / Thành phố *",
        validators=[DataRequired(message="Vui lòng chọn Tỉnh / Thành phố."), Length(max=100)],
    )
    ward_name = StringField(
        "Phường / Xã *",
        validators=[DataRequired(message="Vui lòng chọn Phường / Xã."), Length(max=100)],
    )
    street_address = StringField(
        "Số nhà, tên đường *",
        validators=[DataRequired(message="Vui lòng nhập địa chỉ cụ thể."), Length(min=3, max=200)],
    )
    is_default = BooleanField("Đặt làm địa chỉ giao hàng mặc định")
    submit = SubmitField("Lưu địa chỉ")
