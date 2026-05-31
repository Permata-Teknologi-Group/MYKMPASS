from ninja import NinjaAPI, Schema
from ninja.errors import HttpError
from ninja.security import HttpBearer
from kmauth.models import (
    kmauth_user as User,
    Article, ArticleCategory,
    Announcement,
    Form, FormField, FormResponse, FormResponseAnswer,
    Lingkungan, KepalaKeluarga, Umat,  # ← tambah ini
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

    user_res = http_requests.get(
        "https://api.github.com/user",
        headers={"Authorization": f"Bearer {github_token}"},
        timeout=10,
    )
    github_user = user_res.json()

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

    github_username = github_user.get("login", "")
    avatar_url = github_user.get("avatar_url", "")

    user = User.objects.filter(email=email).first()
    if not user:
        username = github_username
        if User.objects.filter(username=username).exists():
            username = f"{github_username}_{secrets.token_urlsafe(4)}"
        user = User.objects.create_user(
            username=username,
            email=email,
            password=make_password(secrets.token_urlsafe(32)),
            phone_number=None,
            profile_picture=avatar_url,
            is_developer=True,  # ← user dari GitHub = developer
        )
    else:
        # Update flag developer dan avatar
        updated_fields = []
        if not user.is_developer:
            user.is_developer = True
            updated_fields.append("is_developer")
        if avatar_url and not user.profile_picture:
            user.profile_picture = avatar_url
            updated_fields.append("profile_picture")
        if updated_fields:
            user.save(update_fields=updated_fields)

    token = secrets.token_urlsafe(48)
    ACTIVE_TOKENS[token] = str(user.id)

    params = urllib.parse.urlencode({
        "token": token,
        "username": user.username,
    })
    return HttpResponseRedirect(f"{frontend_url}/auth/github/callback?{params}")