import os
import json
import tarfile
import shutil
from pathlib import Path

from natsort import natsorted
from app.screens.cropping.quad_utils import quad_to_list, list_to_quad


class Workspace:
    def __init__(self, path):
        self.path = Path(path)
        self.workspace_dir = self.path.parent / self.path.stem
        self.images_dir = self.workspace_dir / "images"
        self.meta_file = self.workspace_dir / "metadata.json"
        self.metadata = {}
        self.image_list = []
        self._dirty = False

    def exists(self):
        return self.workspace_dir.exists()

    def create(self, source_folder):
        if self.workspace_dir.exists():
            shutil.rmtree(self.workspace_dir)
        self.workspace_dir.mkdir(parents=True)
        self.images_dir.mkdir()
        files = natsorted(os.listdir(source_folder))
        for f in files:
            if os.path.isfile(os.path.join(source_folder, f)):
                ext = os.path.splitext(f)[1].lower()
                if ext == ".jpg":
                    shutil.copy2(os.path.join(source_folder, f), self.images_dir / f)
        self.image_list = natsorted(os.listdir(self.images_dir))
        self.metadata = {img: {"quad": None, "done": False} for img in self.image_list}
        self.save()

    def load(self):
        self.images_dir.mkdir(parents=True, exist_ok=True)
        self.image_list = natsorted(os.listdir(self.images_dir))
        if self.meta_file.exists():
            with open(self.meta_file) as f:
                self.metadata = json.load(f)
        for img in self.image_list:
            if img not in self.metadata:
                self.metadata[img] = {"quad": None, "done": False}
        self._dirty = False

    def save(self):
        with open(self.meta_file, "w") as f:
            json.dump(self.metadata, f, indent=2)

    def pack(self):
        self.save()
        if self.path.exists():
            os.remove(self.path)
        with tarfile.open(self.path, "w") as tar:
            tar.add(self.workspace_dir, arcname=self.path.stem)

    def extract(self):
        if self.workspace_dir.exists():
            shutil.rmtree(self.workspace_dir)
        with tarfile.open(self.path, "r") as tar:
            tar.extractall(self.workspace_dir.parent)
        self.load()

    def set_quad(self, filename, quad):
        self.metadata[filename]["quad"] = (
            quad_to_list(quad) if quad is not None else None
        )
        self._dirty = True

    def set_done(self, filename, done=True):
        self.metadata[filename]["done"] = done
        self._dirty = True

    def get_quad(self, filename):
        q = self.metadata.get(filename, {}).get("quad")
        return list_to_quad(q) if q else None

    def is_done(self, filename):
        return self.metadata.get(filename, {}).get("done", False)

    def flush(self):
        if self._dirty:
            self.save()
            self._dirty = False

    def image_path(self, filename):
        return str(self.images_dir / filename)
