"""Private profile pictures and optional postal addresses."""
import hashlib
import io
import re
import unicodedata
import warnings

from flask import abort, flash, g, redirect, request, send_file, url_for
from PIL import Image, ImageOps, UnidentifiedImageError
from sqlalchemy import select

from .accounts import (account_scope_permission, audit, bp, can, limit,
                       render_profile, require)
from .models import AccountAvatar, Person, PostalAddress, UserAccount

MAX_AVATAR_BYTES = 4 * 1024 * 1024
MAX_AVATAR_PIXELS = 16_000_000
ADDRESS_FIELDS = {"street_address": 150, "address_extra": 150, "postal_code": 20,
                  "city": 100, "country": 100}


def initials(person):
    return "".join(next((char.upper()[:1] for char in unicodedata.normalize("NFC", part)
                         if char.isalnum()), "")
                   for part in (person.first_name, person.last_name)) or "?"


def avatar_view(account, person=None):
    if account is None:
        return {"initials": "ML", "url": ""}
    from .privacy import limited_profile
    if limited_profile(account):
        return {"initials": "?", "url": ""}
    cache = g.setdefault("avatar_views", {})
    if account.id not in cache:
        person = person or g.db.get(Person, account.person_id)
        content_hash = g.db.scalar(select(AccountAvatar.content_hash).where(AccountAvatar.account_id == account.id))
        cache[account.id] = {"initials": initials(person), "url": url_for("accounts.avatar_image",
                            account_id=account.id, v=content_hash) if content_hash else ""}
    return cache[account.id]


def normalized_picture(data):
    if not data or len(data) > MAX_AVATAR_BYTES:
        raise ValueError("Choose a non-empty profile picture up to 4 MiB.")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(data), formats=["PNG", "JPEG", "WEBP"]) as picture:
                if picture.width * picture.height > MAX_AVATAR_PIXELS or getattr(picture, "n_frames", 1) != 1:
                    raise ValueError("Choose a still PNG, JPEG or WebP image up to 16 megapixels.")
                picture.verify()
            with Image.open(io.BytesIO(data), formats=["PNG", "JPEG", "WEBP"]) as picture:
                picture.load()
                oriented = ImageOps.exif_transpose(picture)
                square = ImageOps.fit(oriented.convert("RGBA"), (256, 256), method=Image.Resampling.LANCZOS)
                # Start a new image so EXIF, location, comments and other source
                # metadata never enter the stored avatar or its HTTP response.
                clean = Image.new("RGBA", (256, 256))
                clean.paste(square)
                output = io.BytesIO()
                clean.save(output, format="PNG")
                return output.getvalue()
    except (OSError, SyntaxError, UnidentifiedImageError, Image.DecompressionBombError,
            Image.DecompressionBombWarning):
        raise ValueError("The profile picture could not be read. Use a valid PNG, JPEG or WebP image.") from None


@bp.post("/profile/avatar")
@require()
def avatar_upload():
    limit("avatar_upload", str(g.account.id), 20)
    uploaded = request.files.get("avatar")
    try:
        if not uploaded or not uploaded.filename:
            raise ValueError("Choose a PNG, JPEG or WebP profile picture.")
        try:
            data = normalized_picture(uploaded.read(MAX_AVATAR_BYTES + 1))
        finally:
            uploaded.close()
    except ValueError as error:
        flash(str(error), "error")
        return render_profile("accounts/profile.html", person=g.db.get(Person, g.account.person_id)), 400
    avatar = g.db.get(AccountAvatar, g.account.id)
    if avatar is None:
        avatar = AccountAvatar(account_id=g.account.id)
        g.db.add(avatar)
    avatar.data = data
    avatar.content_hash = hashlib.sha256(data).hexdigest()
    audit("account.avatar_changed", g.account.id)
    flash("Profile picture saved.")
    return redirect(url_for("accounts.profile"))


@bp.post("/profile/avatar/delete")
@require()
def avatar_delete():
    avatar = g.db.get(AccountAvatar, g.account.id)
    if avatar:
        g.db.delete(avatar)
        audit("account.avatar_deleted", g.account.id)
    flash("Profile picture removed. Your initials are displayed instead.")
    return redirect(url_for("accounts.profile"))


def may_view_avatar(target):
    from .privacy import limited_profile
    if limited_profile(target):
        return False
    if target.id == g.account.id or can(account_scope_permission(target)):
        return True
    if not can("chat.use"):
        return False
    from .chat import conversation_allowed
    from .chat_models import ChatMessage, Conversation
    conversations = g.db.scalars(select(Conversation).join(ChatMessage,
        ChatMessage.conversation_id == Conversation.id).where(
        ChatMessage.sender_account_id == target.id).distinct())
    return any(conversation_allowed(g.db, conversation, g.permission_policy, g.account,
               team=conversation.participant_account_id != g.account.id) for conversation in conversations)


@bp.get("/accounts/<int:account_id>/avatar.png")
@require()
def avatar_image(account_id):
    target = g.db.get(UserAccount, account_id)
    if not target:
        abort(404)
    if not may_view_avatar(target):
        abort(403)
    avatar = g.db.get(AccountAvatar, target.id)
    if not avatar:
        abort(404)
    return send_file(io.BytesIO(avatar.data), mimetype="image/png", download_name="avatar.png", max_age=0)


def address_values(account):
    from .privacy import limited_profile
    if limited_profile(account):
        return {key: '' for key in ADDRESS_FIELDS}
    address = g.db.get(PostalAddress, account.person_id)
    return {key: getattr(address, key) if address else "" for key in ADDRESS_FIELDS}


@bp.post("/profile/address")
@require()
def profile_address():
    values = {key: request.form.get(key, "").strip() for key in ADDRESS_FIELDS}
    if any(len(value) > ADDRESS_FIELDS[key] or re.search(r"[\x00-\x1f\x7f]", value)
           for key, value in values.items()):
        flash("Enter single-line address fields within the displayed length limits.", "error")
        return render_profile("accounts/profile.html", person=g.db.get(Person, g.account.person_id),
                              submitted_address=values), 400
    address = g.db.get(PostalAddress, g.account.person_id)
    if any(values.values()):
        if address is None:
            address = PostalAddress(person_id=g.account.person_id)
            g.db.add(address)
        for key, value in values.items():
            setattr(address, key, value)
    elif address:
        g.db.delete(address)
    # Address contents and image data are deliberately excluded from the audit.
    audit("account.address_changed", g.account.id)
    flash("Postal address saved.")
    return redirect(url_for("accounts.profile"))
