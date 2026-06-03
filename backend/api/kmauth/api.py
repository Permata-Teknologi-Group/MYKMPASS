from ninja import NinjaAPI, Schema
from ninja.errors import HttpError
from ninja.security import HttpBearer
from kmauth.models import (
    kmauth_user as User,
    Article, ArticleCategory,
    Announcement,
    Form, FormField, FormResponse, FormResponseAnswer,
    Lingkungan, KepalaKeluarga, Umat,  # ← tambah ini
    IntensiMisa,
)
from django.db.models import Count, Q
from django.contrib.auth.hashers import check_password, make_password  # ← tambah make_password
from django.utils import timezone
from django.utils.text import slugify
from typing import Optional
import secrets
import csv
import io
from ninja import File
from ninja.files import UploadedFile
import requests as http_requests
from django.http import HttpResponseRedirect
import os

KMAPI = NinjaAPI(
    title="KM API",
    description="API for KM Pass.",
    version="1.0.0",
    docs_url="/docs",
    openapi_url="/openapi.json",
)

# ─────────────────────────────────────────
# Simple Token Auth (Bearer)
# ─────────────────────────────────────────

ACTIVE_TOKENS: dict[str, str] = {}

class AuthBearer(HttpBearer):
    def authenticate(self, request, token):
        user_id = ACTIVE_TOKENS.get(token)
        if not user_id:
            return None
        try:
            return User.objects.get(id=user_id)
        except User.DoesNotExist:
            return None

auth = AuthBearer()

# ─────────────────────────────────────────
# Schemas — User
# ─────────────────────────────────────────

class UserSchema(Schema):
    id: str
    email: str
    username: str
    phone_number: str
    profile_picture: Optional[str] = None
    is_developer: bool
    created_at: str
    updated_at: str

class LoginSchema(Schema):
    username: str
    password: str

class LoginResponseSchema(Schema):
    token: str
    user: UserSchema

class UpdateProfileSchema(Schema):
    email: Optional[str] = None
    phone_number: Optional[str] = None
    profile_picture: Optional[str] = None

class ChangePasswordSchema(Schema):
    current_password: str
    new_password: str

# ─────────────────────────────────────────
# Schemas — Article
# ─────────────────────────────────────────

class ArticleCategorySchema(Schema):
    id: str
    name: str
    slug: str

class ArticleSchema(Schema):
    id: str
    title: str
    slug: str
    content: str
    excerpt: Optional[str] = None
    thumbnail: Optional[str] = None
    status: str
    category_id: Optional[str] = None
    author_id: Optional[str] = None
    views: int
    published_at: Optional[str] = None
    created_at: str
    updated_at: str

class ArticleIn(Schema):
    title: str
    content: str
    excerpt: Optional[str] = None
    thumbnail: Optional[str] = None
    status: str = "draft"
    category_id: Optional[str] = None

class ArticleCategoryIn(Schema):
    name: str

# ─────────────────────────────────────────
# Schemas — Announcement
# ─────────────────────────────────────────

class AnnouncementSchema(Schema):
    id: str
    title: str
    content: str
    priority: str
    status: str
    author_id: Optional[str] = None
    target_audience: list
    attachment: Optional[str] = None
    starts_at: Optional[str] = None
    expires_at: Optional[str] = None
    created_at: str
    updated_at: str

class AnnouncementIn(Schema):
    title: str
    content: str
    priority: str = "medium"
    status: str = "draft"
    target_audience: list[str] = []
    attachment: Optional[str] = None
    starts_at: Optional[str] = None
    expires_at: Optional[str] = None

# ─────────────────────────────────────────
# Schemas — Form
# ─────────────────────────────────────────

class FormFieldSchema(Schema):
    id: str
    label: str
    field_type: str
    placeholder: Optional[str] = None
    is_required: bool
    options: list
    order: int

class FormFieldIn(Schema):
    label: str
    field_type: str
    placeholder: Optional[str] = None
    is_required: bool = False
    options: list[str] = []
    order: int = 0

class FormSchema(Schema):
    id: str
    title: str
    description: Optional[str] = None
    status: str
    author_id: Optional[str] = None
    is_anonymous: bool
    max_responses: Optional[int] = None
    starts_at: Optional[str] = None
    expires_at: Optional[str] = None
    created_at: str
    updated_at: str
    fields: list[FormFieldSchema] = []

class FormIn(Schema):
    title: str
    description: Optional[str] = None
    status: str = "draft"
    is_anonymous: bool = False
    max_responses: Optional[int] = None
    starts_at: Optional[str] = None
    expires_at: Optional[str] = None
    fields: list[FormFieldIn] = []

class FormAnswerIn(Schema):
    field_id: str
    value: str

class FormResponseIn(Schema):
    answers: list[FormAnswerIn]

class FormResponseSchema(Schema):
    id: str
    form_id: str
    respondent_id: Optional[str] = None
    submitted_at: str
    answers: list[dict] = []

# ─────────────────────────────────────────
# Schemas — Data Umat
# ─────────────────────────────────────────

class LingkunganSchema(Schema):
    id: str
    nama: str
    keterangan: Optional[str] = None
    created_at: str
    updated_at: str

class LingkunganIn(Schema):
    nama: str
    keterangan: Optional[str] = None

class KepalaKeluargaSchema(Schema):
    id: str
    nama: str
    lingkungan_id: str
    alamat: Optional[str] = None
    no_telepon: Optional[str] = None

class KepalaKeluargaIn(Schema):
    nama: str
    lingkungan_id: str
    alamat: Optional[str] = None
    no_telepon: Optional[str] = None

class UmatSchema(Schema):
    id: str
    nama_lengkap: str
    jenis_kelamin: str
    tanggal_lahir: str
    kelompok_umur: str
    lingkungan_id: str
    kepala_keluarga_id: Optional[str] = None
    no_telepon: Optional[str] = None
    sudah_baptis: bool
    tanggal_baptis: Optional[str] = None
    sudah_komuni: bool
    tanggal_komuni: Optional[str] = None
    sudah_penguatan: bool
    tanggal_penguatan: Optional[str] = None
    created_at: str
    updated_at: str

class UmatIn(Schema):
    nama_lengkap: str
    jenis_kelamin: str
    tanggal_lahir: str
    lingkungan_id: str
    kepala_keluarga_id: Optional[str] = None
    no_telepon: Optional[str] = None
    sudah_baptis: bool = False
    tanggal_baptis: Optional[str] = None
    sudah_komuni: bool = False
    tanggal_komuni: Optional[str] = None
    sudah_penguatan: bool = False
    tanggal_penguatan: Optional[str] = None

class StatPerLingkungan(Schema):
    lingkungan_id: str
    lingkungan_nama: str
    total_umat: int
    total_pria: int
    total_wanita: int
    total_kk: int
    total_baptis: int
    total_komuni: int
    total_penguatan: int
    kelompok_umur: dict

class StatGlobal(Schema):
    total_lingkungan: int
    total_umat: int
    total_pria: int
    total_wanita: int
    total_kk: int
    total_baptis: int
    total_komuni: int
    total_penguatan: int
    kelompok_umur: dict
    per_lingkungan: list[StatPerLingkungan]


# ─────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────

def fmt_dt(dt) -> str:
    return dt.isoformat() if dt else ""

def serialize_user(user) -> dict:
    return {
        "id": str(user.id),
        "username": user.username,
        "email": user.email,
        "phone_number": user.phone_number,
        "profile_picture": user.profile_picture or "",
        "is_developer": user.is_developer,
        "created_at": fmt_dt(user.created_at),
        "updated_at": fmt_dt(user.updated_at),
    }

def serialize_article(a) -> dict:
    return {
        "id": str(a.id),
        "title": a.title,
        "slug": a.slug,
        "content": a.content,
        "excerpt": a.excerpt,
        "thumbnail": a.thumbnail,
        "status": a.status,
        "category_id": str(a.category_id) if a.category_id else None,
        "author_id": str(a.author_id) if a.author_id else None,
        "views": a.views,
        "published_at": fmt_dt(a.published_at),
        "created_at": fmt_dt(a.created_at),
        "updated_at": fmt_dt(a.updated_at),
    }

def serialize_announcement(a) -> dict:
    return {
        "id": str(a.id),
        "title": a.title,
        "content": a.content,
        "priority": a.priority,
        "status": a.status,
        "author_id": str(a.author_id) if a.author_id else None,
        "target_audience": a.target_audience,
        "attachment": a.attachment,
        "starts_at": fmt_dt(a.starts_at),
        "expires_at": fmt_dt(a.expires_at),
        "created_at": fmt_dt(a.created_at),
        "updated_at": fmt_dt(a.updated_at),
    }

def serialize_form(f) -> dict:
    return {
        "id": str(f.id),
        "title": f.title,
        "description": f.description,
        "status": f.status,
        "author_id": str(f.author_id) if f.author_id else None,
        "is_anonymous": f.is_anonymous,
        "max_responses": f.max_responses,
        "starts_at": fmt_dt(f.starts_at),
        "expires_at": fmt_dt(f.expires_at),
        "created_at": fmt_dt(f.created_at),
        "updated_at": fmt_dt(f.updated_at),
        "fields": [
            {
                "id": str(field.id),
                "label": field.label,
                "field_type": field.field_type,
                "placeholder": field.placeholder,
                "is_required": field.is_required,
                "options": field.options,
                "order": field.order,
            }
            for field in f.fields.all()
        ],
    }

def serialize_umat(u) -> dict:
    return {
        "id": str(u.id),
        "nama_lengkap": u.nama_lengkap,
        "jenis_kelamin": u.jenis_kelamin,
        "tanggal_lahir": u.tanggal_lahir.isoformat(),
        "kelompok_umur": u.kelompok_umur,
        "lingkungan_id": str(u.lingkungan_id),
        "kepala_keluarga_id": str(u.kepala_keluarga_id) if u.kepala_keluarga_id else None,
        "no_telepon": u.no_telepon,
        "sudah_baptis": u.sudah_baptis,
        "tanggal_baptis": u.tanggal_baptis.isoformat() if u.tanggal_baptis else None,
        "sudah_komuni": u.sudah_komuni,
        "tanggal_komuni": u.tanggal_komuni.isoformat() if u.tanggal_komuni else None,
        "sudah_penguatan": u.sudah_penguatan,
        "tanggal_penguatan": u.tanggal_penguatan.isoformat() if u.tanggal_penguatan else None,
        "created_at": fmt_dt(u.created_at),
        "updated_at": fmt_dt(u.updated_at),
    }

KELOMPOK_UMUR_KEYS = ['balita', 'anak', 'remaja', 'dewasa_muda', 'dewasa', 'lansia']

def hitung_kelompok_umur(qs) -> dict:
    result = {k: 0 for k in KELOMPOK_UMUR_KEYS}
    for k in KELOMPOK_UMUR_KEYS:
        result[k] = qs.filter(kelompok_umur=k).count()
    return result

def hitung_stat_lingkungan(l: Lingkungan) -> dict:
    qs = l.umat.all()
    return {
        "lingkungan_id": str(l.id),
        "lingkungan_nama": l.nama,
        "total_umat": qs.count(),
        "total_pria": qs.filter(jenis_kelamin='pria').count(),
        "total_wanita": qs.filter(jenis_kelamin='wanita').count(),
        "total_kk": l.kepala_keluarga.count(),
        "total_baptis": qs.filter(sudah_baptis=True).count(),
        "total_komuni": qs.filter(sudah_komuni=True).count(),
        "total_penguatan": qs.filter(sudah_penguatan=True).count(),
        "kelompok_umur": hitung_kelompok_umur(qs),
    }

def unique_slug(model, title, current_id=None) -> str:
    slug = slugify(title)
    qs = model.objects.filter(slug=slug)
    if current_id:
        qs = qs.exclude(id=current_id)
    if qs.exists():
        slug = f"{slug}-{secrets.token_urlsafe(4)}"
    return slug

# ─────────────────────────────────────────
# Endpoints — Auth
# ─────────────────────────────────────────

@KMAPI.post("/register", response={201: UserSchema})
def register(request, email: str, password: str, phone_number: str, username: str):
    if User.objects.filter(username=username).exists():
        raise HttpError(400, "Username sudah dipakai.")
    if User.objects.filter(email=email).exists():
        raise HttpError(400, "Email sudah terdaftar.")
    if User.objects.filter(phone_number=phone_number).exists():
        raise HttpError(400, "Nomor HP sudah terdaftar.")

    user = User.objects.create_user(
        username=username,
        email=email,
        password=password,
        phone_number=phone_number,
    )
    return 201, serialize_user(user)


@KMAPI.post("/login", response={200: LoginResponseSchema})
def login(request, data: LoginSchema):
    try:
        user = User.objects.get(username=data.username)
    except User.DoesNotExist:
        raise HttpError(401, "Username atau password salah.")

    if not check_password(data.password, user.password):
        raise HttpError(401, "Username atau password salah.")

    token = secrets.token_urlsafe(48)
    ACTIVE_TOKENS[token] = str(user.id)

    return {"token": token, "user": serialize_user(user)}


@KMAPI.post("/logout", auth=auth, response={200: str})
def logout(request):
    to_delete = [k for k, v in ACTIVE_TOKENS.items() if v == str(request.auth.id)]
    for k in to_delete:
        del ACTIVE_TOKENS[k]
    return "Logout berhasil."


@KMAPI.get("/me", auth=auth, response={200: UserSchema})
def me(request):
    return serialize_user(request.auth)


@KMAPI.patch("/me", auth=auth, response={200: UserSchema})
def update_profile(request, data: UpdateProfileSchema):
    user = request.auth
    if data.email and data.email != user.email:
        if User.objects.filter(email=data.email).exclude(id=user.id).exists():
            raise HttpError(400, "Email sudah dipakai.")
        user.email = data.email
    if data.phone_number and data.phone_number != user.phone_number:
        if User.objects.filter(phone_number=data.phone_number).exclude(id=user.id).exists():
            raise HttpError(400, "Nomor HP sudah dipakai.")
        user.phone_number = data.phone_number
    if data.profile_picture is not None:
        user.profile_picture = data.profile_picture
    user.save()
    return serialize_user(user)


@KMAPI.post("/me/change-password", auth=auth, response={200: str})
def change_password(request, data: ChangePasswordSchema):
    user = request.auth
    if not check_password(data.current_password, user.password):
        raise HttpError(400, "Password saat ini salah.")
    if len(data.new_password) < 8:
        raise HttpError(400, "Password minimal 8 karakter.")
    user.password = make_password(data.new_password)
    user.save(update_fields=["password"])
    return "Password berhasil diubah."

# ─────────────────────────────────────────
# Endpoints — Article Category
# ─────────────────────────────────────────

@KMAPI.get("/articles/categories", response={200: list[ArticleCategorySchema]})
def list_categories(request):
    return 200, [
        {"id": str(c.id), "name": c.name, "slug": c.slug}
        for c in ArticleCategory.objects.all()
    ]

@KMAPI.post("/articles/categories", auth=auth, response={201: ArticleCategorySchema})
def create_category(request, data: ArticleCategoryIn):
    slug = unique_slug(ArticleCategory, data.name)
    cat = ArticleCategory.objects.create(name=data.name, slug=slug)
    return 201, {"id": str(cat.id), "name": cat.name, "slug": cat.slug}

# ─────────────────────────────────────────
# Endpoints — Article
# ─────────────────────────────────────────

@KMAPI.get("/articles", response={200: list[ArticleSchema]})
def list_articles(request):
    return 200, [serialize_article(a) for a in Article.objects.select_related("author", "category").all()]

@KMAPI.get("/articles/{article_id}", response={200: ArticleSchema})
def get_article(request, article_id: str):
    try:
        a = Article.objects.get(id=article_id)
        a.views += 1
        a.save(update_fields=["views"])
        return serialize_article(a)
    except Article.DoesNotExist:
        raise HttpError(404, "Artikel tidak ditemukan.")

@KMAPI.post("/articles", auth=auth, response={201: ArticleSchema})
def create_article(request, data: ArticleIn):
    slug = unique_slug(Article, data.title)
    published_at = timezone.now() if data.status == "published" else None
    a = Article.objects.create(
        title=data.title,
        slug=slug,
        content=data.content,
        excerpt=data.excerpt,
        thumbnail=data.thumbnail,
        status=data.status,
        category_id=data.category_id,
        author=request.auth,
        published_at=published_at,
    )
    return 201, serialize_article(a)

@KMAPI.put("/articles/{article_id}", auth=auth, response={200: ArticleSchema})
def update_article(request, article_id: str, data: ArticleIn):
    try:
        a = Article.objects.get(id=article_id)
    except Article.DoesNotExist:
        raise HttpError(404, "Artikel tidak ditemukan.")

    a.title = data.title
    a.slug = unique_slug(Article, data.title, current_id=article_id)
    a.content = data.content
    a.excerpt = data.excerpt
    a.thumbnail = data.thumbnail
    a.category_id = data.category_id
    if data.status == "published" and a.status != "published":
        a.published_at = timezone.now()
    a.status = data.status
    a.save()
    return serialize_article(a)

@KMAPI.delete("/articles/{article_id}", auth=auth, response={200: str})
def delete_article(request, article_id: str):
    try:
        Article.objects.get(id=article_id).delete()
    except Article.DoesNotExist:
        raise HttpError(404, "Artikel tidak ditemukan.")
    return "Artikel berhasil dihapus."

# ─────────────────────────────────────────
# Endpoints — Announcement
# ─────────────────────────────────────────

@KMAPI.get("/announcements", response={200: list[AnnouncementSchema]})
def list_announcements(request):
    return 200, [serialize_announcement(a) for a in Announcement.objects.all()]

@KMAPI.get("/announcements/{announcement_id}", response={200: AnnouncementSchema})
def get_announcement(request, announcement_id: str):
    try:
        return serialize_announcement(Announcement.objects.get(id=announcement_id))
    except Announcement.DoesNotExist:
        raise HttpError(404, "Pengumuman tidak ditemukan.")

@KMAPI.post("/announcements", auth=auth, response={201: AnnouncementSchema})
def create_announcement(request, data: AnnouncementIn):
    from django.utils.dateparse import parse_datetime
    a = Announcement.objects.create(
        title=data.title,
        content=data.content,
        priority=data.priority,
        status=data.status,
        author=request.auth,
        target_audience=data.target_audience,
        attachment=data.attachment,
        starts_at=parse_datetime(data.starts_at) if data.starts_at else None,
        expires_at=parse_datetime(data.expires_at) if data.expires_at else None,
    )
    return 201, serialize_announcement(a)

@KMAPI.put("/announcements/{announcement_id}", auth=auth, response={200: AnnouncementSchema})
def update_announcement(request, announcement_id: str, data: AnnouncementIn):
    from django.utils.dateparse import parse_datetime
    try:
        a = Announcement.objects.get(id=announcement_id)
    except Announcement.DoesNotExist:
        raise HttpError(404, "Pengumuman tidak ditemukan.")

    a.title = data.title
    a.content = data.content
    a.priority = data.priority
    a.status = data.status
    a.target_audience = data.target_audience
    a.attachment = data.attachment
    a.starts_at = parse_datetime(data.starts_at) if data.starts_at else None
    a.expires_at = parse_datetime(data.expires_at) if data.expires_at else None
    a.save()
    return serialize_announcement(a)

@KMAPI.delete("/announcements/{announcement_id}", auth=auth, response={200: str})
def delete_announcement(request, announcement_id: str):
    try:
        Announcement.objects.get(id=announcement_id).delete()
    except Announcement.DoesNotExist:
        raise HttpError(404, "Pengumuman tidak ditemukan.")
    return "Pengumuman berhasil dihapus."

# ─────────────────────────────────────────
# Endpoints — Form
# ─────────────────────────────────────────

@KMAPI.get("/forms", response={200: list[FormSchema]})
def list_forms(request):
    return 200, [serialize_form(f) for f in Form.objects.prefetch_related("fields").all()]

@KMAPI.get("/forms/{form_id}", response={200: FormSchema})
def get_form(request, form_id: str):
    try:
        return serialize_form(Form.objects.prefetch_related("fields").get(id=form_id))
    except Form.DoesNotExist:
        raise HttpError(404, "Form tidak ditemukan.")

@KMAPI.post("/forms", auth=auth, response={201: FormSchema})
def create_form(request, data: FormIn):
    from django.utils.dateparse import parse_datetime
    f = Form.objects.create(
        title=data.title,
        description=data.description,
        status=data.status,
        author=request.auth,
        is_anonymous=data.is_anonymous,
        max_responses=data.max_responses,
        starts_at=parse_datetime(data.starts_at) if data.starts_at else None,
        expires_at=parse_datetime(data.expires_at) if data.expires_at else None,
    )
    for field in data.fields:
        FormField.objects.create(
            form=f,
            label=field.label,
            field_type=field.field_type,
            placeholder=field.placeholder,
            is_required=field.is_required,
            options=field.options,
            order=field.order,
        )
    return 201, serialize_form(f)

@KMAPI.put("/forms/{form_id}", auth=auth, response={200: FormSchema})
def update_form(request, form_id: str, data: FormIn):
    from django.utils.dateparse import parse_datetime
    try:
        f = Form.objects.get(id=form_id)
    except Form.DoesNotExist:
        raise HttpError(404, "Form tidak ditemukan.")

    f.title = data.title
    f.description = data.description
    f.status = data.status
    f.is_anonymous = data.is_anonymous
    f.max_responses = data.max_responses
    f.starts_at = parse_datetime(data.starts_at) if data.starts_at else None
    f.expires_at = parse_datetime(data.expires_at) if data.expires_at else None
    f.save()

    f.fields.all().delete()
    for field in data.fields:
        FormField.objects.create(
            form=f,
            label=field.label,
            field_type=field.field_type,
            placeholder=field.placeholder,
            is_required=field.is_required,
            options=field.options,
            order=field.order,
        )
    return serialize_form(f)

@KMAPI.delete("/forms/{form_id}", auth=auth, response={200: str})
def delete_form(request, form_id: str):
    try:
        Form.objects.get(id=form_id).delete()
    except Form.DoesNotExist:
        raise HttpError(404, "Form tidak ditemukan.")
    return "Form berhasil dihapus."

# ─────────────────────────────────────────
# Endpoints — Form Response
# ─────────────────────────────────────────

@KMAPI.post("/forms/{form_id}/submit", response={201: FormResponseSchema})
def submit_form(request, form_id: str, data: FormResponseIn):
    try:
        f = Form.objects.prefetch_related("fields").get(id=form_id, status="published")
    except Form.DoesNotExist:
        raise HttpError(404, "Form tidak ditemukan atau belum dipublish.")

    if f.max_responses and f.responses.count() >= f.max_responses:
        raise HttpError(400, "Form sudah mencapai batas maksimal respons.")

    if f.expires_at and f.expires_at < timezone.now():
        raise HttpError(400, "Form sudah ditutup.")

    required_field_ids = set(str(field.id) for field in f.fields.filter(is_required=True))
    answered_field_ids = {a.field_id for a in data.answers}
    if required_field_ids - answered_field_ids:
        raise HttpError(400, "Ada field wajib yang belum diisi.")

    respondent = None
    if not f.is_anonymous and hasattr(request, "auth") and request.auth:
        respondent = request.auth

    response = FormResponse.objects.create(form=f, respondent=respondent)
    answers = []
    for ans in data.answers:
        try:
            field = f.fields.get(id=ans.field_id)
        except FormField.DoesNotExist:
            raise HttpError(400, f"Field {ans.field_id} tidak valid.")
        answer = FormResponseAnswer.objects.create(response=response, field=field, value=ans.value)
        answers.append({"field_id": str(field.id), "label": field.label, "value": answer.value})

    return 201, {
        "id": str(response.id),
        "form_id": str(f.id),
        "respondent_id": str(respondent.id) if respondent else None,
        "submitted_at": fmt_dt(response.submitted_at),
        "answers": answers,
    }

@KMAPI.get("/forms/{form_id}/responses", auth=auth, response={200: list[FormResponseSchema]})
def list_responses(request, form_id: str):
    try:
        f = Form.objects.get(id=form_id)
    except Form.DoesNotExist:
        raise HttpError(404, "Form tidak ditemukan.")

    result = []
    for r in f.responses.prefetch_related("answers__field").all():
        result.append({
            "id": str(r.id),
            "form_id": str(f.id),
            "respondent_id": str(r.respondent_id) if r.respondent_id else None,
            "submitted_at": fmt_dt(r.submitted_at),
            "answers": [
                {"field_id": str(a.field_id), "label": a.field.label, "value": a.value}
                for a in r.answers.all()
            ],
        })
    return 200, result

# ─────────────────────────────────────────
# Endpoints — Lingkungan
# ─────────────────────────────────────────

@KMAPI.get("/lingkungan", response={200: list[LingkunganSchema]})
def list_lingkungan(request):
    return 200, [
        {"id": str(l.id), "nama": l.nama, "keterangan": l.keterangan,
         "created_at": fmt_dt(l.created_at), "updated_at": fmt_dt(l.updated_at)}
        for l in Lingkungan.objects.all()
    ]

@KMAPI.post("/lingkungan", auth=auth, response={201: LingkunganSchema})
def create_lingkungan(request, data: LingkunganIn):
    if Lingkungan.objects.filter(nama=data.nama).exists():
        raise HttpError(400, "Nama lingkungan sudah ada.")
    l = Lingkungan.objects.create(nama=data.nama, keterangan=data.keterangan)
    return 201, {"id": str(l.id), "nama": l.nama, "keterangan": l.keterangan,
                 "created_at": fmt_dt(l.created_at), "updated_at": fmt_dt(l.updated_at)}

@KMAPI.put("/lingkungan/{lingkungan_id}", auth=auth, response={200: LingkunganSchema})
def update_lingkungan(request, lingkungan_id: str, data: LingkunganIn):
    try:
        l = Lingkungan.objects.get(id=lingkungan_id)
    except Lingkungan.DoesNotExist:
        raise HttpError(404, "Lingkungan tidak ditemukan.")
    l.nama = data.nama
    l.keterangan = data.keterangan
    l.save()
    return {"id": str(l.id), "nama": l.nama, "keterangan": l.keterangan,
            "created_at": fmt_dt(l.created_at), "updated_at": fmt_dt(l.updated_at)}

@KMAPI.delete("/lingkungan/{lingkungan_id}", auth=auth, response={200: str})
def delete_lingkungan(request, lingkungan_id: str):
    try:
        Lingkungan.objects.get(id=lingkungan_id).delete()
    except Lingkungan.DoesNotExist:
        raise HttpError(404, "Lingkungan tidak ditemukan.")
    return "Lingkungan berhasil dihapus."

# ─────────────────────────────────────────
# Endpoints — Kepala Keluarga
# ─────────────────────────────────────────

@KMAPI.get("/kk", response={200: list[KepalaKeluargaSchema]})
def list_kk(request, lingkungan_id: Optional[str] = None):
    qs = KepalaKeluarga.objects.all()
    if lingkungan_id:
        qs = qs.filter(lingkungan_id=lingkungan_id)
    return 200, [
        {"id": str(k.id), "nama": k.nama, "lingkungan_id": str(k.lingkungan_id),
         "alamat": k.alamat, "no_telepon": k.no_telepon}
        for k in qs
    ]

@KMAPI.post("/kk", auth=auth, response={201: KepalaKeluargaSchema})
def create_kk(request, data: KepalaKeluargaIn):
    try:
        Lingkungan.objects.get(id=data.lingkungan_id)
    except Lingkungan.DoesNotExist:
        raise HttpError(404, "Lingkungan tidak ditemukan.")
    k = KepalaKeluarga.objects.create(
        nama=data.nama,
        lingkungan_id=data.lingkungan_id,
        alamat=data.alamat,
        no_telepon=data.no_telepon,
    )
    return 201, {"id": str(k.id), "nama": k.nama, "lingkungan_id": str(k.lingkungan_id),
                 "alamat": k.alamat, "no_telepon": k.no_telepon}

@KMAPI.put("/kk/{kk_id}", auth=auth, response={200: KepalaKeluargaSchema})
def update_kk(request, kk_id: str, data: KepalaKeluargaIn):
    try:
        k = KepalaKeluarga.objects.get(id=kk_id)
    except KepalaKeluarga.DoesNotExist:
        raise HttpError(404, "Kepala keluarga tidak ditemukan.")
    k.nama = data.nama
    k.lingkungan_id = data.lingkungan_id
    k.alamat = data.alamat
    k.no_telepon = data.no_telepon
    k.save()
    return {"id": str(k.id), "nama": k.nama, "lingkungan_id": str(k.lingkungan_id),
            "alamat": k.alamat, "no_telepon": k.no_telepon}

@KMAPI.delete("/kk/{kk_id}", auth=auth, response={200: str})
def delete_kk(request, kk_id: str):
    try:
        KepalaKeluarga.objects.get(id=kk_id).delete()
    except KepalaKeluarga.DoesNotExist:
        raise HttpError(404, "Kepala keluarga tidak ditemukan.")
    return "Kepala keluarga berhasil dihapus."

# ─────────────────────────────────────────
# Endpoints — Umat
# ─────────────────────────────────────────

@KMAPI.post("/umat/upload", auth=auth, response={200: dict})
def upload_umat(request, file: UploadedFile = File(...)):
    """
    Upload data umat via CSV atau Excel.
    Format kolom wajib:
    nama_lengkap, jenis_kelamin, tanggal_lahir, lingkungan,
    kepala_keluarga (opsional), no_telepon (opsional),
    sudah_baptis, tanggal_baptis (opsional),
    sudah_komuni, tanggal_komuni (opsional),
    sudah_penguatan, tanggal_penguatan (opsional)
    """
    from datetime import date

    ext = file.name.split('.')[-1].lower()
    errors = []
    created = 0
    skipped = 0

    def parse_bool(val: str) -> bool:
        return str(val).strip().lower() in ('1', 'true', 'ya', 'yes', 'y')

    def parse_date(val: str):
        if not val or str(val).strip() == '':
            return None
        val = str(val).strip()
        for fmt in ('%Y-%m-%d', '%d/%m/%Y', '%d-%m-%Y', '%d/%m/%y'):
            try:
                return date.fromisoformat(val) if fmt == '%Y-%m-%d' else __import__('datetime').datetime.strptime(val, fmt).date()
            except ValueError:
                continue
        return None

    def process_rows(rows):
        nonlocal created, skipped
        for i, row in enumerate(rows, start=2):  # start=2 karena baris 1 = header
            try:
                nama = str(row.get('nama_lengkap', '')).strip()
                jk = str(row.get('jenis_kelamin', '')).strip().lower()
                tgl_lahir_raw = str(row.get('tanggal_lahir', '')).strip()
                nama_lingkungan = str(row.get('lingkungan', '')).strip()

                # Validasi wajib
                if not nama:
                    errors.append(f"Baris {i}: nama_lengkap kosong.")
                    skipped += 1
                    continue
                if jk not in ('pria', 'wanita'):
                    errors.append(f"Baris {i}: jenis_kelamin '{jk}' tidak valid (pria/wanita).")
                    skipped += 1
                    continue

                tgl_lahir = parse_date(tgl_lahir_raw)
                if not tgl_lahir:
                    errors.append(f"Baris {i}: tanggal_lahir '{tgl_lahir_raw}' tidak valid.")
                    skipped += 1
                    continue

                if not nama_lingkungan:
                    errors.append(f"Baris {i}: lingkungan kosong.")
                    skipped += 1
                    continue

                # Cari atau buat lingkungan
                lingkungan, _ = Lingkungan.objects.get_or_create(nama=nama_lingkungan)

                # Cari KK (opsional)
                kk = None
                nama_kk = str(row.get('kepala_keluarga', '')).strip()
                if nama_kk:
                    kk, _ = KepalaKeluarga.objects.get_or_create(
                        nama=nama_kk,
                        lingkungan=lingkungan,
                    )

                Umat.objects.create(
                    nama_lengkap=nama,
                    jenis_kelamin=jk,
                    tanggal_lahir=tgl_lahir,
                    kelompok_umur='balita',  # di-override oleh save()
                    lingkungan=lingkungan,
                    kepala_keluarga=kk,
                    no_telepon=str(row.get('no_telepon', '')).strip() or None,
                    sudah_baptis=parse_bool(row.get('sudah_baptis', False)),
                    tanggal_baptis=parse_date(str(row.get('tanggal_baptis', ''))),
                    sudah_komuni=parse_bool(row.get('sudah_komuni', False)),
                    tanggal_komuni=parse_date(str(row.get('tanggal_komuni', ''))),
                    sudah_penguatan=parse_bool(row.get('sudah_penguatan', False)),
                    tanggal_penguatan=parse_date(str(row.get('tanggal_penguatan', ''))),
                )
                created += 1

            except Exception as e:
                errors.append(f"Baris {i}: {str(e)}")
                skipped += 1

    # ── CSV ──
    if ext == 'csv':
        try:
            content = file.read().decode('utf-8-sig')  # utf-8-sig handles BOM dari Excel
            reader = csv.DictReader(io.StringIO(content))
            process_rows(reader)
        except Exception as e:
            raise HttpError(400, f"Gagal membaca CSV: {str(e)}")

    # ── Excel ──
    elif ext in ('xlsx', 'xls'):
        try:
            import openpyxl
            wb = openpyxl.load_workbook(io.BytesIO(file.read()), data_only=True)
            ws = wb.active
            headers = [str(cell.value).strip() if cell.value else '' for cell in ws[1]]
            rows = []
            for row in ws.iter_rows(min_row=2, values_only=True):
                row_dict = {headers[j]: (str(v).strip() if v is not None else '') for j, v in enumerate(row)}
                if any(v for v in row_dict.values()):  # skip baris kosong
                    rows.append(row_dict)
            process_rows(rows)
        except ImportError:
            raise HttpError(500, "openpyxl belum diinstall. Jalankan: pip install openpyxl")
        except Exception as e:
            raise HttpError(400, f"Gagal membaca Excel: {str(e)}")

    else:
        raise HttpError(400, "Format file tidak didukung. Gunakan .csv, .xlsx, atau .xls")

    return {
        "created": created,
        "skipped": skipped,
        "errors": errors[:20],  # maksimal 20 error ditampilkan
        "total_errors": len(errors),
    }


@KMAPI.get("/umat/template", response=None)
def download_template(request):
    """Download template CSV untuk upload data umat."""
    from django.http import HttpResponse

    content = (
        "nama_lengkap,jenis_kelamin,tanggal_lahir,lingkungan,kepala_keluarga,"
        "no_telepon,sudah_baptis,tanggal_baptis,sudah_komuni,tanggal_komuni,"
        "sudah_penguatan,tanggal_penguatan\n"
        "Budi Santoso,pria,1990-05-15,Lingkungan Santo Petrus,Budi Santoso,"
        "08123456789,ya,1990-06-01,ya,2000-05-15,tidak,,\n"
        "Maria Dewi,wanita,1995-03-20,Lingkungan Santo Petrus,Budi Santoso,"
        "08987654321,ya,1995-04-10,ya,2005-03-20,ya,2010-05-01\n"
    )

    response = HttpResponse(content, content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="template_umat.csv"'
    return response

@KMAPI.get("/umat", response={200: list[UmatSchema]})
def list_umat(request, lingkungan_id: Optional[str] = None, jenis_kelamin: Optional[str] = None,
              kelompok_umur: Optional[str] = None, sakramen: Optional[str] = None):
    qs = Umat.objects.all()
    if lingkungan_id:
        qs = qs.filter(lingkungan_id=lingkungan_id)
    if jenis_kelamin:
        qs = qs.filter(jenis_kelamin=jenis_kelamin)
    if kelompok_umur:
        qs = qs.filter(kelompok_umur=kelompok_umur)
    if sakramen == 'baptis':
        qs = qs.filter(sudah_baptis=True)
    elif sakramen == 'komuni':
        qs = qs.filter(sudah_komuni=True)
    elif sakramen == 'penguatan':
        qs = qs.filter(sudah_penguatan=True)
    return 200, [serialize_umat(u) for u in qs]

@KMAPI.get("/umat/{umat_id}", response={200: UmatSchema})
def get_umat(request, umat_id: str):
    try:
        return serialize_umat(Umat.objects.get(id=umat_id))
    except Umat.DoesNotExist:
        raise HttpError(404, "Data umat tidak ditemukan.")

@KMAPI.post("/umat", auth=auth, response={201: UmatSchema})
def create_umat(request, data: UmatIn):
    from datetime import date
    try:
        Lingkungan.objects.get(id=data.lingkungan_id)
    except Lingkungan.DoesNotExist:
        raise HttpError(404, "Lingkungan tidak ditemukan.")
    u = Umat.objects.create(
        nama_lengkap=data.nama_lengkap,
        jenis_kelamin=data.jenis_kelamin,
        tanggal_lahir=date.fromisoformat(data.tanggal_lahir),
        kelompok_umur='balita',  # akan di-override oleh save()
        lingkungan_id=data.lingkungan_id,
        kepala_keluarga_id=data.kepala_keluarga_id,
        no_telepon=data.no_telepon,
        sudah_baptis=data.sudah_baptis,
        tanggal_baptis=date.fromisoformat(data.tanggal_baptis) if data.tanggal_baptis else None,
        sudah_komuni=data.sudah_komuni,
        tanggal_komuni=date.fromisoformat(data.tanggal_komuni) if data.tanggal_komuni else None,
        sudah_penguatan=data.sudah_penguatan,
        tanggal_penguatan=date.fromisoformat(data.tanggal_penguatan) if data.tanggal_penguatan else None,
    )
    return 201, serialize_umat(u)

@KMAPI.put("/umat/{umat_id}", auth=auth, response={200: UmatSchema})
def update_umat(request, umat_id: str, data: UmatIn):
    from datetime import date
    try:
        u = Umat.objects.get(id=umat_id)
    except Umat.DoesNotExist:
        raise HttpError(404, "Data umat tidak ditemukan.")
    u.nama_lengkap = data.nama_lengkap
    u.jenis_kelamin = data.jenis_kelamin
    u.tanggal_lahir = date.fromisoformat(data.tanggal_lahir)
    u.lingkungan_id = data.lingkungan_id
    u.kepala_keluarga_id = data.kepala_keluarga_id
    u.no_telepon = data.no_telepon
    u.sudah_baptis = data.sudah_baptis
    u.tanggal_baptis = date.fromisoformat(data.tanggal_baptis) if data.tanggal_baptis else None
    u.sudah_komuni = data.sudah_komuni
    u.tanggal_komuni = date.fromisoformat(data.tanggal_komuni) if data.tanggal_komuni else None
    u.sudah_penguatan = data.sudah_penguatan
    u.tanggal_penguatan = date.fromisoformat(data.tanggal_penguatan) if data.tanggal_penguatan else None
    u.save()  # auto-hitung kelompok_umur
    return serialize_umat(u)

@KMAPI.delete("/umat/{umat_id}", auth=auth, response={200: str})
def delete_umat(request, umat_id: str):
    try:
        Umat.objects.get(id=umat_id).delete()
    except Umat.DoesNotExist:
        raise HttpError(404, "Data umat tidak ditemukan.")
    return "Data umat berhasil dihapus."

# ─────────────────────────────────────────
# Endpoints — Statistik
# ─────────────────────────────────────────

@KMAPI.get("/statistik", response={200: StatGlobal})
def statistik(request):
    semua_umat = Umat.objects.all()
    semua_lingkungan = Lingkungan.objects.prefetch_related("umat", "kepala_keluarga").all()

    return {
        "total_lingkungan": semua_lingkungan.count(),
        "total_umat": semua_umat.count(),
        "total_pria": semua_umat.filter(jenis_kelamin='pria').count(),
        "total_wanita": semua_umat.filter(jenis_kelamin='wanita').count(),
        "total_kk": KepalaKeluarga.objects.count(),
        "total_baptis": semua_umat.filter(sudah_baptis=True).count(),
        "total_komuni": semua_umat.filter(sudah_komuni=True).count(),
        "total_penguatan": semua_umat.filter(sudah_penguatan=True).count(),
        "kelompok_umur": hitung_kelompok_umur(semua_umat),
        "per_lingkungan": [hitung_stat_lingkungan(l) for l in semua_lingkungan],
    }

@KMAPI.get("/statistik/lingkungan/{lingkungan_id}", response={200: StatPerLingkungan})
def statistik_lingkungan(request, lingkungan_id: str):
    try:
        l = Lingkungan.objects.prefetch_related("umat", "kepala_keluarga").get(id=lingkungan_id)
    except Lingkungan.DoesNotExist:
        raise HttpError(404, "Lingkungan tidak ditemukan.")
    return hitung_stat_lingkungan(l)

# ─────────────────────────────────────────
# GitHub OAuth
# ─────────────────────────────────────────

@KMAPI.get("/auth/github", response=None)
def github_login(request):
    """Redirect ke GitHub OAuth page."""
    client_id = os.getenv("GITHUB_CLIENT_ID")
    redirect_uri = os.getenv("GITHUB_REDIRECT_URI")
    scope = "read:user user:email"
    github_url = (
        f"https://github.com/login/oauth/authorize"
        f"?client_id={client_id}"
        f"&redirect_uri={redirect_uri}"
        f"&scope={scope}"
    )
    return HttpResponseRedirect(github_url)


@KMAPI.get("/auth/github/callback", response=None)
def github_callback(request):
    import urllib.parse
    frontend_url = os.getenv("FRONTEND_URL", "http://localhost:3000")
    code = request.GET.get("code")

    if not code:
        return HttpResponseRedirect(f"{frontend_url}/auth/login?error=no_code")

    # ── Tukar code → access token ──
    token_res = http_requests.post(
        "https://github.com/login/oauth/access_token",
        json={
            "client_id": os.getenv("GITHUB_CLIENT_ID"),
            "client_secret": os.getenv("GITHUB_CLIENT_SECRET"),
            "code": code,
            "redirect_uri": os.getenv("GITHUB_REDIRECT_URI"),
        },
        headers={"Accept": "application/json"},
        timeout=10,
    )
    token_data = token_res.json()
    github_token = token_data.get("access_token")
    if not github_token:
        return HttpResponseRedirect(f"{frontend_url}/auth/login?error=token_failed")

    # ── Ambil data user dari GitHub ──
    user_res = http_requests.get(
        "https://api.github.com/user",
        headers={"Authorization": f"Bearer {github_token}"},
        timeout=10,
    )
    github_user = user_res.json()

    # ── Ambil email ──
    email = github_user.get("email")
    if not email:
        email_res = http_requests.get(
            "https://api.github.com/user/emails",
            headers={"Authorization": f"Bearer {github_token}"},
            timeout=10,
        )
        emails = email_res.json()
        primary = next((e for e in emails if e.get("primary") and e.get("verified")), None)
        email = primary["email"] if primary else None

    if not email:
        return HttpResponseRedirect(f"{frontend_url}/auth/login?error=no_email")

    # ── Cek apakah user sudah terdaftar ──
    user = User.objects.filter(email=email).first()

    # ← PERUBAHAN UTAMA: tolak kalau belum register
    if not user:
        params = urllib.parse.urlencode({"email": email})
        return HttpResponseRedirect(
            f"{frontend_url}/auth/login?error=github_not_registered&{params}"
        )

    # ── Update is_developer & avatar ──
    updated_fields = []
    if not user.is_developer:
        user.is_developer = True
        updated_fields.append("is_developer")
    if github_user.get("avatar_url") and not user.profile_picture:
        user.profile_picture = github_user.get("avatar_url")
        updated_fields.append("profile_picture")
    if updated_fields:
        user.save(update_fields=updated_fields)

    # ── Generate token ──
    token = secrets.token_urlsafe(48)
    ACTIVE_TOKENS[token] = str(user.id)

    params = urllib.parse.urlencode({
        "token": token,
        "username": user.username,
    })
    return HttpResponseRedirect(f"{frontend_url}/auth/github/callback?{params}")

import sys
import django
import platform
from django.db import connection

# ─────────────────────────────────────────
# Dev Auth Guard
# ─────────────────────────────────────────

class DevBearer(HttpBearer):
    """Hanya developer yang boleh akses endpoint /dev/*"""
    def authenticate(self, request, token):
        user_id = ACTIVE_TOKENS.get(token)
        if not user_id:
            return None
        try:
            user = User.objects.get(id=user_id)
            return user if user.is_developer else None
        except User.DoesNotExist:
            return None

dev_auth = DevBearer()

# ─────────────────────────────────────────
# Schemas — Dev
# ─────────────────────────────────────────

class TokenInfoSchema(Schema):
    token_preview: str
    user_id: str
    username: str
    email: str
    is_developer: bool

class UserAdminSchema(Schema):
    id: str
    username: str
    email: str
    phone_number: Optional[str] = None
    profile_picture: Optional[str] = None
    is_developer: bool
    is_staff: bool
    is_superuser: bool
    is_active: bool
    created_at: str
    last_login: Optional[str] = None

class UpdateUserRoleSchema(Schema):
    is_developer: Optional[bool] = None
    is_staff: Optional[bool] = None
    is_active: Optional[bool] = None

class ApiLogSchema(Schema):
    id: int
    method: str
    path: str
    status_code: int
    duration_ms: float
    user_id: Optional[str] = None
    ip_address: str
    created_at: str

class SystemInfoSchema(Schema):
    python_version: str
    django_version: str
    platform: str
    database: str
    total_users: int
    total_active_tokens: int
    installed_packages: list[dict]

# ─────────────────────────────────────────
# Model — API Log (tambah di models.py juga)
# ─────────────────────────────────────────
# Tambahkan model ini di kmauth/models.py:
#
# class ApiLog(models.Model):
#     method = models.CharField(max_length=10)
#     path = models.CharField(max_length=500)
#     status_code = models.IntegerField()
#     duration_ms = models.FloatField()
#     user = models.ForeignKey('kmauth_user', on_delete=models.SET_NULL, null=True, blank=True)
#     ip_address = models.CharField(max_length=50, blank=True)
#     request_body = models.TextField(blank=True, null=True)
#     response_summary = models.TextField(blank=True, null=True)
#     created_at = models.DateTimeField(auto_now_add=True)
#
#     class Meta:
#         db_table = 'api_log'
#         ordering = ['-created_at']

# ─────────────────────────────────────────
# Middleware — API Logger (tambah di core/middleware.py)
# ─────────────────────────────────────────
# import time
# from kmauth.models import ApiLog
#
# class ApiLoggerMiddleware:
#     def __init__(self, get_response):
#         self.get_response = get_response
#
#     def __call__(self, request):
#         start = time.time()
#         response = self.get_response(request)
#         duration = (time.time() - start) * 1000
#
#         if request.path.startswith('/api/'):
#             try:
#                 user = None
#                 auth = request.headers.get('Authorization', '')
#                 if auth.startswith('Bearer '):
#                     from kmauth.api import ACTIVE_TOKENS
#                     from kmauth.models import kmauth_user
#                     token = auth.split(' ')[1]
#                     user_id = ACTIVE_TOKENS.get(token)
#                     if user_id:
#                         user = kmauth_user.objects.filter(id=user_id).first()
#
#                 ip = request.META.get('HTTP_X_FORWARDED_FOR', '').split(',')[0].strip() \
#                      or request.META.get('REMOTE_ADDR', '')
#
#                 ApiLog.objects.create(
#                     method=request.method,
#                     path=request.path,
#                     status_code=response.status_code,
#                     duration_ms=round(duration, 2),
#                     user=user,
#                     ip_address=ip,
#                 )
#             except Exception:
#                 pass
#
#         return response

# ─────────────────────────────────────────
# Endpoints — Dev: System Info
# ─────────────────────────────────────────

@KMAPI.get("/dev/system", auth=dev_auth, response={200: SystemInfoSchema})
def dev_system_info(request):
    import pkg_resources
    packages = [
        {"name": p.project_name, "version": p.version}
        for p in sorted(pkg_resources.working_set, key=lambda x: x.project_name.lower())
    ]
    return {
        "python_version": sys.version,
        "django_version": django.get_version(),
        "platform": platform.platform(),
        "database": connection.vendor,
        "total_users": User.objects.count(),
        "total_active_tokens": len(ACTIVE_TOKENS),
        "installed_packages": packages,
    }


@KMAPI.get("/dev/db-health", auth=dev_auth, response={200: dict})
def dev_db_health(request):
    tables = {}

    try:
        # ── Coba query PostgreSQL-specific dulu ──
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT
                    tablename,
                    pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) as size,
                    n_live_tup as row_count
                FROM pg_stat_user_tables
                ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC
            """)
            rows = cursor.fetchall()
            for row in rows:
                tables[row[0]] = {
                    "size": row[1],
                    "row_count": int(row[2]),
                }

    except Exception:
        # ── Fallback: hitung manual dari Django ORM ──
        from django.apps import apps
        with connection.cursor() as cursor:
            for model in apps.get_models():
                table = model._meta.db_table
                try:
                    cursor.execute(f'SELECT COUNT(*) FROM "{table}"')
                    count = cursor.fetchone()[0]
                    tables[table] = {
                        "size": "N/A",
                        "row_count": count,
                    }
                except Exception:
                    tables[table] = {
                        "size": "N/A",
                        "row_count": -1,
                    }

    return {
        "status": "healthy",
        "vendor": connection.vendor,
        "tables": tables,
    }

# ─────────────────────────────────────────
# Endpoints — Dev: Token Management
# ─────────────────────────────────────────

@KMAPI.get("/dev/tokens", auth=dev_auth, response={200: list[TokenInfoSchema]})
def dev_list_tokens(request):
    result = []
    for token, user_id in ACTIVE_TOKENS.items():
        try:
            user = User.objects.get(id=user_id)
            result.append({
                "token_preview": token[:8] + "..." + token[-4:],
                "user_id": str(user.id),
                "username": user.username,
                "email": user.email,
                "is_developer": user.is_developer,
            })
        except User.DoesNotExist:
            pass
    return result


@KMAPI.delete("/dev/tokens/{user_id}", auth=dev_auth, response={200: str})
def dev_revoke_user_tokens(request, user_id: str):
    """Force logout — revoke semua token milik user tertentu."""
    to_delete = [k for k, v in ACTIVE_TOKENS.items() if v == user_id]
    for k in to_delete:
        del ACTIVE_TOKENS[k]
    return f"{len(to_delete)} token direvoke untuk user {user_id}."


@KMAPI.delete("/dev/tokens", auth=dev_auth, response={200: str})
def dev_revoke_all_tokens(request):
    """Revoke semua token kecuali milik requester."""
    my_id = str(request.auth.id)
    to_delete = [k for k, v in ACTIVE_TOKENS.items() if v != my_id]
    for k in to_delete:
        del ACTIVE_TOKENS[k]
    return f"{len(to_delete)} token direvoke."

# ─────────────────────────────────────────
# Endpoints — Dev: User Management
# ─────────────────────────────────────────

@KMAPI.get("/dev/users", auth=dev_auth, response={200: list[UserAdminSchema]})
def dev_list_users(request, search: Optional[str] = None):
    qs = User.objects.all().order_by('-date_joined')
    if search:
        from django.db.models import Q
        qs = qs.filter(
            Q(username__icontains=search) |
            Q(email__icontains=search)
        )
    return [
        {
            "id": str(u.id),
            "username": u.username,
            "email": u.email,
            "phone_number": u.phone_number,
            "profile_picture": u.profile_picture or "",
            "is_developer": u.is_developer,
            "is_staff": u.is_staff,
            "is_superuser": u.is_superuser,
            "is_active": u.is_active,
            "created_at": fmt_dt(u.date_joined),
            "last_login": fmt_dt(u.last_login),
        }
        for u in qs
    ]


@KMAPI.patch("/dev/users/{user_id}", auth=dev_auth, response={200: UserAdminSchema})
def dev_update_user_role(request, user_id: str, data: UpdateUserRoleSchema):
    try:
        user = User.objects.get(id=user_id)
    except User.DoesNotExist:
        raise HttpError(404, "User tidak ditemukan.")

    # Tidak boleh edit diri sendiri
    if str(request.auth.id) == user_id:
        raise HttpError(400, "Tidak bisa mengedit akun sendiri via endpoint ini.")

    if data.is_developer is not None:
        user.is_developer = data.is_developer
    if data.is_staff is not None:
        user.is_staff = data.is_staff
    if data.is_active is not None:
        user.is_active = data.is_active
    user.save()

    return {
        "id": str(user.id),
        "username": user.username,
        "email": user.email,
        "phone_number": user.phone_number,
        "profile_picture": user.profile_picture or "",
        "is_developer": user.is_developer,
        "is_staff": user.is_staff,
        "is_superuser": user.is_superuser,
        "is_active": user.is_active,
        "created_at": fmt_dt(user.date_joined),
        "last_login": fmt_dt(user.last_login),
    }


@KMAPI.delete("/dev/users/{user_id}", auth=dev_auth, response={200: str})
def dev_delete_user(request, user_id: str):
    if str(request.auth.id) == user_id:
        raise HttpError(400, "Tidak bisa menghapus akun sendiri.")
    try:
        user = User.objects.get(id=user_id)
        username = user.username
        # Revoke tokens dulu
        to_delete = [k for k, v in ACTIVE_TOKENS.items() if v == user_id]
        for k in to_delete:
            del ACTIVE_TOKENS[k]
        user.delete()
        return f"User '{username}' berhasil dihapus."
    except User.DoesNotExist:
        raise HttpError(404, "User tidak ditemukan.")


@KMAPI.post("/dev/users/{user_id}/reset-password", auth=dev_auth, response={200: str})
def dev_reset_password(request, user_id: str):
    """Reset password user ke random string dan return password barunya."""
    try:
        user = User.objects.get(id=user_id)
    except User.DoesNotExist:
        raise HttpError(404, "User tidak ditemukan.")

    new_password = secrets.token_urlsafe(12)
    user.password = make_password(new_password)
    user.save(update_fields=["password"])

    # Revoke semua token user ini
    to_delete = [k for k, v in ACTIVE_TOKENS.items() if v == user_id]
    for k in to_delete:
        del ACTIVE_TOKENS[k]

    return f"Password baru: {new_password}"

# ─────────────────────────────────────────
# Endpoints — Dev: API Logs
# ─────────────────────────────────────────

@KMAPI.get("/dev/logs", auth=dev_auth, response={200: list[ApiLogSchema]})
def dev_api_logs(request, limit: int = 100, method: Optional[str] = None,
                 status: Optional[int] = None, path: Optional[str] = None):
    from kmauth.models import ApiLog
    qs = ApiLog.objects.all()
    if method:
        qs = qs.filter(method=method.upper())
    if status:
        qs = qs.filter(status_code=status)
    if path:
        qs = qs.filter(path__icontains=path)
    qs = qs[:limit]
    return [
        {
            "id": log.id,
            "method": log.method,
            "path": log.path,
            "status_code": log.status_code,
            "duration_ms": log.duration_ms,
            "user_id": str(log.user_id) if log.user_id else None,
            "ip_address": log.ip_address,
            "created_at": fmt_dt(log.created_at),
        }
        for log in qs
    ]


@KMAPI.delete("/dev/logs", auth=dev_auth, response={200: str})
def dev_clear_logs(request):
    from kmauth.models import ApiLog
    count = ApiLog.objects.count()
    ApiLog.objects.all().delete()
    return f"{count} log dihapus."


@KMAPI.get("/dev/logs/stats", auth=dev_auth, response={200: dict})
def dev_log_stats(request):
    from kmauth.models import ApiLog
    from django.db.models import Avg, Count

    total = ApiLog.objects.count()
    by_method = dict(ApiLog.objects.values_list('method').annotate(count=Count('id')))
    by_status = dict(ApiLog.objects.values_list('status_code').annotate(count=Count('id')))
    avg_duration = ApiLog.objects.aggregate(avg=Avg('duration_ms'))['avg'] or 0
    slowest = list(
        ApiLog.objects.order_by('-duration_ms')[:5].values('method', 'path', 'duration_ms', 'status_code')
    )
    errors = ApiLog.objects.filter(status_code__gte=400).count()

    return {
        "total_requests": total,
        "total_errors": errors,
        "error_rate": round((errors / total * 100) if total > 0 else 0, 2),
        "avg_duration_ms": round(avg_duration, 2),
        "by_method": by_method,
        "by_status": by_status,
        "slowest_endpoints": slowest,
    }

# ─────────────────────────────────────────
# Endpoints — Dev: Data Management
# ─────────────────────────────────────────

@KMAPI.get("/dev/export/{model_name}", auth=dev_auth, response=None)
def dev_export_data(request, model_name: str):
    """Export data model ke CSV."""
    from django.http import HttpResponse
    import csv as csv_module

    MODEL_MAP = {
        'users': (User, ['id', 'username', 'email', 'phone_number', 'is_developer', 'is_active', 'date_joined']),
        'umat': (__import__('kmauth.models', fromlist=['Umat']).Umat, [
            'id', 'nama_lengkap', 'jenis_kelamin', 'tanggal_lahir', 'kelompok_umur',
            'lingkungan__nama', 'sudah_baptis', 'sudah_komuni', 'sudah_penguatan'
        ]),
        'lingkungan': (Lingkungan, ['id', 'nama', 'keterangan', 'created_at']),
    }

    if model_name not in MODEL_MAP:
        raise HttpError(400, f"Model '{model_name}' tidak tersedia. Pilihan: {', '.join(MODEL_MAP.keys())}")

    model_class, fields = MODEL_MAP[model_name]

    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = f'attachment; filename="{model_name}_export.csv"'
    response.write('\ufeff')  # BOM untuk Excel

    writer = csv_module.writer(response)
    writer.writerow(fields)

    for obj in model_class.objects.all().values(*fields):
        writer.writerow([obj.get(f, '') for f in fields])

    return response


@KMAPI.post("/dev/seed", auth=dev_auth, response={200: str})
def dev_seed_data(request):
    """Seed data dummy untuk testing."""
    import random
    from datetime import date, timedelta

    if User.objects.filter(username='test_user').exists():
        return "Seed sudah pernah dijalankan sebelumnya."

    # Buat lingkungan dummy
    lingkungan_names = ['Santo Petrus', 'Santa Maria', 'Santo Paulus', 'Santo Yohanes']
    lingkungans = [
        Lingkungan.objects.get_or_create(nama=name)[0]
        for name in lingkungan_names
    ]

    # Buat umat dummy
    created = 0
    for i in range(20):
        l = random.choice(lingkungans)
        jk = random.choice(['pria', 'wanita'])
        tgl = date.today() - timedelta(days=random.randint(365*5, 365*70))
        Umat.objects.create(
            nama_lengkap=f"Test Umat {i+1}",
            jenis_kelamin=jk,
            tanggal_lahir=tgl,
            kelompok_umur='dewasa',
            lingkungan=l,
            sudah_baptis=random.choice([True, False]),
            sudah_komuni=random.choice([True, False]),
            sudah_penguatan=random.choice([True, False]),
        )
        created += 1

    return f"Seed selesai: {len(lingkungans)} lingkungan, {created} umat."


@KMAPI.delete("/dev/truncate/{model_name}", auth=dev_auth, response={200: str})
def dev_truncate(request, model_name: str):
    """Hapus semua data dari model tertentu."""
    MODEL_MAP = {
        'umat': Umat,
        'lingkungan': Lingkungan,
        'kk': KepalaKeluarga,
        'announcements': Announcement,
        'articles': Article,
        'forms': Form,
    }

    if model_name not in MODEL_MAP:
        raise HttpError(400, f"Model '{model_name}' tidak tersedia.")

    model_class = MODEL_MAP[model_name]
    count = model_class.objects.count()
    model_class.objects.all().delete()
    return f"{count} data '{model_name}' dihapus."

import os
import uuid
from ninja import File
from ninja.files import UploadedFile
from django.conf import settings
from PIL import Image as PilImage
import io

@KMAPI.post("/me/upload-picture", auth=auth, response={200: UserSchema})
def upload_profile_picture(request, file: UploadedFile = File(...)):
    """Upload profile picture — resize & simpan ke media/profile_pictures/"""

    # ── Validasi tipe file ──
    allowed = ['image/jpeg', 'image/png', 'image/webp']
    if file.content_type not in allowed:
        raise HttpError(400, "Format file tidak didukung. Gunakan JPG, PNG, atau WebP.")

    # ── Validasi ukuran (maks 5MB) ──
    content = file.read()
    if len(content) > 5 * 1024 * 1024:
        raise HttpError(400, "Ukuran file maksimal 5MB.")

    # ── Resize & compress dengan Pillow ──
    try:
        img = PilImage.open(io.BytesIO(content))

        # Convert ke RGB kalau RGBA/P (PNG transparan)
        if img.mode in ('RGBA', 'P'):
            img = img.convert('RGB')

        # Crop square dari tengah
        w, h = img.size
        min_dim = min(w, h)
        left = (w - min_dim) // 2
        top = (h - min_dim) // 2
        img = img.crop((left, top, left + min_dim, top + min_dim))

        # Resize ke 400x400
        img = img.resize((400, 400), PilImage.LANCZOS)

    except Exception:
        raise HttpError(400, "File bukan gambar yang valid.")

    # ── Simpan file ──
    upload_dir = os.path.join(settings.MEDIA_ROOT, 'profile_pictures')
    os.makedirs(upload_dir, exist_ok=True)

    filename = f"{uuid.uuid4().hex}.jpg"
    filepath = os.path.join(upload_dir, filename)

    img.save(filepath, 'JPEG', quality=85, optimize=True)

    # ── Hapus foto lama kalau ada ──
    user = request.auth
    if user.profile_picture:
        old_path = user.profile_picture.replace(
            f"{settings.MEDIA_URL}", settings.MEDIA_ROOT + '/'
        )
        if os.path.exists(old_path):
            try:
                os.remove(old_path)
            except Exception:
                pass

    # ── Update URL di database ──
    picture_url = f"{settings.MEDIA_URL}profile_pictures/{filename}"
    user.profile_picture = picture_url
    user.save(update_fields=["profile_picture"])

    return serialize_user(user)

# ─────────────────────────────────────────
# Schemas — Intensi Misa
# ─────────────────────────────────────────

class IntensiMisaSchema(Schema):
    id: str
    user_id: Optional[str] = None
    nama_pengaju: str
    intensi: str
    tanggal_misa: str
    jenis_intensi: str
    status: str
    reviewed_by_id: Optional[str] = None
    reviewed_at: Optional[str] = None
    catatan_admin: Optional[str] = None
    created_at: str
    updated_at: str

class IntensiMisaIn(Schema):
    nama_pengaju: str
    intensi: str
    tanggal_misa: str       # format: YYYY-MM-DD
    jenis_intensi: str

class ReviewIntensiSchema(Schema):
    status: str             # approved / rejected
    catatan_admin: Optional[str] = None

# ─────────────────────────────────────────
# Helper
# ─────────────────────────────────────────

def serialize_intensi(i) -> dict:
    return {
        "id": str(i.id),
        "user_id": str(i.user_id) if i.user_id else None,
        "nama_pengaju": i.nama_pengaju,
        "intensi": i.intensi,
        "tanggal_misa": i.tanggal_misa.isoformat(),
        "jenis_intensi": i.jenis_intensi,
        "status": i.status,
        "reviewed_by_id": str(i.reviewed_by_id) if i.reviewed_by_id else None,
        "reviewed_at": fmt_dt(i.reviewed_at),
        "catatan_admin": i.catatan_admin,
        "created_at": fmt_dt(i.created_at),
        "updated_at": fmt_dt(i.updated_at),
    }

# ─────────────────────────────────────────
# Endpoints — Intensi Misa (publik)
# ─────────────────────────────────────────

@KMAPI.post("/intensi", response={201: IntensiMisaSchema})
def create_intensi(request, data: IntensiMisaIn):
    """Siapa saja bisa submit intensi — login opsional."""
    from datetime import date

    # Validasi jenis intensi
    valid_jenis = [j.value for j in IntensiMisa.JenisIntensi]
    if data.jenis_intensi not in valid_jenis:
        raise HttpError(400, f"Jenis intensi tidak valid. Pilihan: {', '.join(valid_jenis)}")

    # Validasi tanggal — tidak boleh di masa lalu
    tgl = date.fromisoformat(data.tanggal_misa)
    if tgl < date.today():
        raise HttpError(400, "Tanggal misa tidak boleh di masa lalu.")

    # Cek apakah request dari user yang login
    user = None
    auth_header = request.headers.get('Authorization', '')
    if auth_header.startswith('Bearer '):
        token = auth_header.split(' ')[1]
        user_id = ACTIVE_TOKENS.get(token)
        if user_id:
            try:
                user = User.objects.get(id=user_id)
            except User.DoesNotExist:
                pass

    intensi = IntensiMisa.objects.create(
        user=user,
        nama_pengaju=data.nama_pengaju,
        intensi=data.intensi,
        tanggal_misa=tgl,
        jenis_intensi=data.jenis_intensi,
        status='pending',
    )
    return 201, serialize_intensi(intensi)


@KMAPI.get("/intensi/approved", response={200: list[IntensiMisaSchema]})
def list_intensi_approved(request, tanggal: Optional[str] = None):
    """List intensi yang sudah diapprove — publik."""
    qs = IntensiMisa.objects.filter(status='approved')
    if tanggal:
        from datetime import date
        try:
            tgl = date.fromisoformat(tanggal)
            qs = qs.filter(tanggal_misa=tgl)
        except ValueError:
            raise HttpError(400, "Format tanggal tidak valid. Gunakan YYYY-MM-DD.")
    return 200, [serialize_intensi(i) for i in qs]


# ─────────────────────────────────────────
# Endpoints — Intensi Misa (admin)
# ─────────────────────────────────────────

@KMAPI.get("/intensi", auth=auth, response={200: list[IntensiMisaSchema]})
def list_intensi_admin(request, status: Optional[str] = None, tanggal: Optional[str] = None):
    """List semua intensi — hanya admin."""
    qs = IntensiMisa.objects.all()
    if status:
        qs = qs.filter(status=status)
    if tanggal:
        from datetime import date
        try:
            qs = qs.filter(tanggal_misa=date.fromisoformat(tanggal))
        except ValueError:
            raise HttpError(400, "Format tanggal tidak valid.")
    return 200, [serialize_intensi(i) for i in qs]


@KMAPI.patch("/intensi/{intensi_id}/review", auth=auth, response={200: IntensiMisaSchema})
def review_intensi(request, intensi_id: str, data: ReviewIntensiSchema):
    """Approve atau reject intensi."""
    if data.status not in ('approved', 'rejected'):
        raise HttpError(400, "Status harus 'approved' atau 'rejected'.")

    try:
        intensi = IntensiMisa.objects.get(id=intensi_id)
    except IntensiMisa.DoesNotExist:
        raise HttpError(404, "Intensi tidak ditemukan.")

    if intensi.status != 'pending':
        raise HttpError(400, f"Intensi sudah di-{intensi.status}, tidak bisa diubah.")

    intensi.status = data.status
    intensi.reviewed_by = request.auth
    intensi.reviewed_at = timezone.now()
    intensi.catatan_admin = data.catatan_admin
    intensi.save()

    return serialize_intensi(intensi)


@KMAPI.delete("/intensi/{intensi_id}", auth=auth, response={200: str})
def delete_intensi(request, intensi_id: str):
    try:
        IntensiMisa.objects.get(id=intensi_id).delete()
    except IntensiMisa.DoesNotExist:
        raise HttpError(404, "Intensi tidak ditemukan.")
    return "Intensi berhasil dihapus."