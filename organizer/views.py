from django.shortcuts import render
from django.http import FileResponse
from django.utils import timezone
from django.contrib.auth.decorators import login_required
from .models import OrganizeHistory

import tempfile
import os
import zipfile


def organize_files(request):
    if request.method == "POST":

        uploaded_files = request.FILES.getlist("files")
        selected_folders = request.POST.getlist("folders")

        # ---------- CUSTOM ORGANIZE RULES ----------
        raw_keywords = request.POST.getlist("keywords[]")
        raw_folders = request.POST.getlist("custom_folders[]")

        # clean rules (ignore empty)
        custom_rules = []
        for k, f in zip(raw_keywords, raw_folders):
            if k.strip() and f.strip():
                custom_rules.append((k.lower().strip(), f.strip()))

        # ---------- ZIP NAME ----------
        zip_base_name = request.POST.get("zip_name", "organized_files").strip()
        if not zip_base_name:
            zip_base_name = "organized_files"

        zip_base_name = zip_base_name.replace(" ", "_")

        timestamp = timezone.now().strftime("%Y%m%d_%H%M%S")
        zip_filename = f"{zip_base_name}_{timestamp}.zip"

        # ---------- TEMP ZIP (WINDOWS SAFE) ----------
        temp_zip = tempfile.NamedTemporaryFile(delete=False, suffix=".zip")
        zip_path = temp_zip.name
        temp_zip.close()

        file_count = 0
        used_names = set()  # avoid duplicates

        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zipf:
            for f in uploaded_files:

                filename_lower = f.name.lower()
                ext = os.path.splitext(f.name)[1].lower()
                target_folder = None

                # ---------- 1. CUSTOM ORGANIZE (PRIORITY) ----------
                for keyword, folder in custom_rules:
                    if keyword in filename_lower:
                        target_folder = folder
                        break

                # ---------- 2. DEFAULT ORGANIZE ----------
                if not target_folder:
                    if ext in [".jpg", ".jpeg", ".png"] and "Images" in selected_folders:
                        target_folder = "Images"

                    elif ext in [".pdf", ".docx", ".txt"] and "Documents" in selected_folders:
                        target_folder = "Documents"

                    elif ext in [".mp4", ".avi", ".mkv"] and "Videos" in selected_folders:
                        target_folder = "Videos"

                    elif ext in [".mp3", ".wav"] and "Music" in selected_folders:
                        target_folder = "Music"

                if not target_folder:
                    continue

                # ---------- HANDLE DUPLICATE FILE NAMES ----------
                final_name = f.name
                counter = 1
                while f"{target_folder}/{final_name}" in used_names:
                    name, extn = os.path.splitext(f.name)
                    final_name = f"{name}_{counter}{extn}"
                    counter += 1

                used_names.add(f"{target_folder}/{final_name}")

                zipf.writestr(f"{target_folder}/{final_name}", f.read())
                file_count += 1

        # ---------- SAVE HISTORY (METADATA ONLY) ----------
        if file_count > 0:
            OrganizeHistory.objects.create(
                user=request.user if request.user.is_authenticated else None,
                file_count=file_count,
                method="ZIP Download"
            )

        response = FileResponse(
            open(zip_path, "rb"),
            as_attachment=True,
            filename=zip_filename
        )

        # cleanup after response
        response.close = lambda *args, **kwargs: os.remove(zip_path)

        return response

    return render(request, "organize.html")


# ---------- HISTORY VIEW ----------
@login_required
def history(request):
    records = OrganizeHistory.objects.filter(
        user=request.user
    ).order_by("-organized_at")

    return render(request, "history.html", {
        "records": records
    })
