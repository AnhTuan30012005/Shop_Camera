"""Biểu mẫu Flask-WTF và kiểm tra hợp lệ dữ liệu đầu vào cho Shop_Camera."""

from flask_wtf import FlaskForm
from flask_wtf.file import FileAllowed, FileField
from wtforms import (
    IntegerField,
    PasswordField,
    RadioField,
    SelectField,
    StringField,
    SubmitField,
    TextAreaField,
)
from wtforms.validators import DataRequired, Email, Length, NumberRange, Optional, Regexp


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
    shipping_address = StringField(
        "Địa chỉ giao hàng / Ghi chú nhận máy *",
        validators=[DataRequired(message="Vui lòng nhập địa chỉ giao hàng."), Length(max=255)],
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
    mount_type = SelectField(
        "Chuẩn ngàm (Mount) *",
        choices=[
            ("Sony E", "Sony E"),
            ("Canon RF", "Canon RF"),
            ("Canon EF", "Canon EF"),
            ("Fujifilm X", "Fujifilm X"),
            ("Nikon Z", "Nikon Z"),
            ("Micro Four Thirds", "Micro Four Thirds"),
            ("Universal", "Dùng chung (Universal / Phụ kiện)"),
        ],
        validators=[DataRequired()],
    )
    price = IntegerField(
        "Giá bán (VNĐ) *",
        validators=[
            DataRequired(message="Vui lòng nhập giá bán."),
            NumberRange(min=10000, message="Giá bán tối thiểu 10.000 đ."),
        ],
    )
    original_price = IntegerField(
        "Giá niêm yết (VNĐ)",
        validators=[Optional(), NumberRange(min=10000, message="Giá niêm yết tối thiểu 10.000 đ.")],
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
    specs_json = TextAreaField(
        "Thông số kỹ thuật (JSON)",
        default='{"sensor": "", "iso": "", "weight_g": 0}',
        validators=[Optional()],
    )
    description = TextAreaField("Mô tả chi tiết", validators=[Optional()])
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
