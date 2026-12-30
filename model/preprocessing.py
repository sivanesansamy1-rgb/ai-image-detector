"""Shared, class-blind preprocessing. No function here ever receives a label."""
import io, os, random, zipfile
import numpy as np
from PIL import Image, ImageCms, ImageFilter, ImageOps

def decode_rgb(data, config):
    image = Image.open(io.BytesIO(data))
    image.load()
    image = ImageOps.exif_transpose(image)
    icc = image.info.get("icc_profile")
    if icc and image.mode in ("RGB", "RGBA", "CMYK"):
        try:
            image = ImageCms.profileToProfile(
                image, ImageCms.ImageCmsProfile(io.BytesIO(icc)), ImageCms.createProfile("sRGB"),
                outputMode="RGBA" if image.mode == "RGBA" else "RGB")
        except (ImageCms.PyCMSError, OSError):
            pass  # unreadable colour profile: keep the stored pixel values
    if image.mode.startswith("I"):
        image = Image.fromarray((np.asarray(image) / 257).clip(0, 255).astype(np.uint8))
    if image.mode in ("RGBA", "LA") or "transparency" in image.info:
        image = image.convert("RGBA")
        background = Image.new("RGBA", image.size, tuple(config["alpha_background"]) + (255,))
        image = Image.alpha_composite(background, image)
    return image.convert("RGB")

def resize_short_side(image, target, method):
    scale = target / min(image.size)
    size = tuple(max(target, round(side * scale)) for side in image.size)
    return image.resize(size, method)

def jpeg_roundtrip(image, quality):
    buffer = io.BytesIO()
    image.save(buffer, "JPEG", quality=quality, subsampling=2)
    return Image.open(io.BytesIO(buffer.getvalue())).convert("RGB")

def train_transform(image, config, rng):
    crop = config["crop_size"]
    method = rng.choice([Image.Resampling.BILINEAR, Image.Resampling.BICUBIC, Image.Resampling.LANCZOS])
    image = resize_short_side(image, rng.randint(*config["train_short_side"]), method)
    left = rng.randint(0, image.width - crop)
    top = rng.randint(0, image.height - crop)
    image = image.crop((left, top, left + crop, top + crop))
    if rng.random() < config["horizontal_flip_probability"]:
        image = ImageOps.mirror(image)
    if rng.random() < config["train_blur_probability"]:
        image = image.filter(ImageFilter.GaussianBlur(rng.uniform(*config["train_blur_radius"])))
    if rng.random() < config["train_jpeg_probability"]:
        image = jpeg_roundtrip(image, rng.randint(*config["jpeg_quality"]))
    return image

def eval_transform(image, config, sha256, jpeg=True):
    """Deterministic. jpeg=False gives the clean view used for comparison reports."""
    crop = config["crop_size"]
    image = resize_short_side(image, config["eval_short_side"], Image.Resampling.BICUBIC)
    left, top = (image.width - crop) // 2, (image.height - crop) // 2
    image = image.crop((left, top, left + crop, top + crop))
    if jpeg:
        low, high = config["jpeg_quality"]
        image = jpeg_roundtrip(image, low + int(sha256[:8], 16) % (high - low + 1))
    return image

class DetectorDataset:
    """Map-style dataset for torch DataLoader. Call set_epoch() before each training epoch."""
    def __init__(self, frame, shard_dir, config, training, allow_test=False, jpeg=True):
        splits = set(frame["split"])
        if training and splits != {"train"}:
            raise ValueError("Augmentation is for the train split only")
        if not allow_test and splits - {"train", "val"}:
            raise ValueError("Test data is locked. Use allow_test=True only for the final evaluation")
        self.rows = frame[["shard_zip", "member", "sha256", "label"]].to_dict("records")
        self.shard_dir, self.config = str(shard_dir), config
        self.training, self.jpeg, self.epoch = training, jpeg, 0
        self._archives, self._pid = {}, None

    def set_epoch(self, epoch):
        self.epoch = epoch

    def __len__(self):
        return len(self.rows)

    def _read(self, row):
        if self._pid != os.getpid():  # each worker opens its own file handles
            self._archives, self._pid = {}, os.getpid()
        name = row["shard_zip"]
        if name not in self._archives:
            self._archives[name] = zipfile.ZipFile(os.path.join(self.shard_dir, name))
        return self._archives[name].read(row["member"])

    def __getitem__(self, index):
        import torch
        row = self.rows[index]
        image = decode_rgb(self._read(row), self.config)
        if self.training:
            rng = random.Random(f"{self.config['seed']}-{self.epoch}-{row['sha256']}")
            image = train_transform(image, self.config, rng)
        else:
            image = eval_transform(image, self.config, row["sha256"], self.jpeg)
        pixels = torch.from_numpy(np.array(image)).permute(2, 0, 1).float() / 255
        return pixels, int(row["label"])
