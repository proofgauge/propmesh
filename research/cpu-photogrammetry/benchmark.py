"""Standalone CPU-only sparse SfM benchmark. Not a renderable object generator."""
import argparse
import json
import os
from pathlib import Path
import statistics
import time

import pycolmap as pc

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("photos", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--camera-mode", choices=("single", "auto", "per_image", "per_folder"), default="auto")
    parser.add_argument("--high-detail", action="store_true")
    parser.add_argument("--mask-dir",type=Path,help="optional local directory with exact-name grayscale masks")
    args = parser.parse_args()
    photos, out = args.photos.resolve(strict=True), args.output.resolve()
    if not photos.is_dir() or out.exists():
        parser.error("input must be an existing directory; output must be new")
    entries = list(photos.iterdir())
    if args.camera_mode == "per_folder":
        if any(not p.is_dir() or p.is_symlink() for p in entries):
            parser.error("per_folder mode requires only ordinary immediate child folders")
        raw = [p for folder in entries for p in folder.iterdir()]
    else:
        raw = entries
    if not 6 <= len(raw) <= 64 or any(
        not p.is_file() or p.is_symlink() or p.suffix.lower() not in (".jpg", ".jpeg", ".png")
        or p.stat().st_size > 25_000_000 for p in raw
    ):
        parser.error("provide 6–64 ordinary JPEG or PNG files, <=25MB each; no nested directories")
    if sum(x.stat().st_size for x in raw) > 300_000_000:
        parser.error("image input exceeds byte budget")
    reader=pc.ImageReaderOptions()
    if args.mask_dir is not None:
        mask_dir=args.mask_dir.resolve(strict=True)
        if not mask_dir.is_dir():parser.error("mask directory does not exist")
        for photo in raw:
            mp=mask_dir/(str(photo.relative_to(photos))+".png")
            if not mp.is_file() or mp.is_symlink() or not mp.resolve().is_relative_to(mask_dir):
                parser.error("every input photo must have a local checked mask")
            if mp.stat().st_size>25_000_000:parser.error("mask exceeds byte budget")
        reader.mask_path=mask_dir
    out.mkdir()
    sparse = out / "sparse"
    sparse.mkdir()
    db = out / "features.db"
    mode = {"single": pc.CameraMode.SINGLE, "auto":pc.CameraMode.AUTO, "per_image":pc.CameraMode.PER_IMAGE, "per_folder":pc.CameraMode.PER_FOLDER}[args.camera_mode]
    extract = pc.FeatureExtractionOptions()
    extract.max_image_size = 2400 if args.high_detail else 1600
    if args.high_detail:
        extract.sift.max_num_features = 12000
    extract.num_threads = 4
    extract.use_gpu = False
    match = pc.FeatureMatchingOptions()
    match.num_threads = 4
    match.use_gpu = False
    match.guided_matching = args.high_detail
    mapper = pc.IncrementalPipelineOptions()
    mapper.num_threads = 4
    mapper.mapper.num_threads = 4
    mapper.ba_use_gpu = False
    mapper.random_seed = 42
    mapper.mapper.random_seed = 42
    mapper.triangulation.random_seed = 42
    mapper.max_runtime_seconds = 420
    started = time.perf_counter()
    pc.extract_features(db, photos, camera_mode=mode, reader_options=reader, extraction_options=extract, device=pc.Device.cpu)
    extracted = time.perf_counter()
    pc.match_exhaustive(db, matching_options=match, device=pc.Device.cpu)
    matched = time.perf_counter()
    models = pc.incremental_mapping(db, photos, sparse, options=mapper)
    mapped = time.perf_counter()
    result = {
        "pycolmap":pc.__version__, "cuda_available":pc.has_cuda, "device":"cpu", "threads":4,
        "input_count":len(raw), "camera_mode":args.camera_mode, "high_detail":args.high_detail,"feature_masks":args.mask_dir is not None,
        "seconds":{"features":extracted-started,"matching":matched-extracted,"mapping":mapped-matched},
        "models":[]
    }
    for key, rec in sorted(models.items()):
        errors = sorted(float(point.error) for point in rec.points3D.values())
        item = {
           "id":key, "valid":rec.is_valid(), "registered":rec.num_reg_images(),
           "sparse_points":rec.num_points3D(),
           "mean_reprojection_px":rec.compute_mean_reprojection_error() if errors else None,
           "median_reprojection_px":statistics.median(errors) if errors else None,
           "mean_track_length":rec.compute_mean_track_length() if errors else None
        }
        rec.export_PLY(out / f"sparse-{key}.ply")
        result["models"].append(item)
    result["complete_mesh_generated"] = False
    (out/"report.json").write_text(json.dumps(result, indent=2,allow_nan=False)+"\n")
    print(json.dumps(result,indent=2,allow_nan=False))
if __name__=="__main__":
    os.environ.setdefault("OMP_NUM_THREADS", "4")
    main()
