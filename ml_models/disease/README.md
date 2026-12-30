# Disease model

These scripts make `backend/data/disease_model.pt` and `backend/data/disease_model_info.json`.
The older scripts in `ml_models/` are kept for history and are not used.

The model is EfficientNet-B0 with 20 classes: 19 for corn, pepper, potato and tomato, and one for every other picture.

## Photos

| Source | What it is | Used for |
|---|---|---|
| [PlantVillage](https://github.com/spMohanty/PlantVillage-Dataset) (Hughes and Salathé, 2015) | Single leaves on a plain background | Training, validation and the laboratory test |
| [PlantDoc](https://github.com/pratikkayal/PlantDoc-Dataset) (Singh and others, 2020), CC BY 4.0 | Photos from fields and the web | Training and validation (its training part), field test (its test part) |
| `ml_models/real_field_images` | 15 project photos | Test only |

The photos are not in this repository. Put them in `ml_models/work`, which Git ignores:

- `pv`: a clone of the PlantVillage repository (`raw/color` and `leaf-map.json` are enough)
- `plantdoc.zip`: the PlantDoc repository as a zip file
- `efficientnet_b0_rwightman-7f5810bc.pth`: the ImageNet start weights from download.pytorch.org

## Steps

Use a Python environment with a CUDA build of PyTorch 2.5.1 and the packages of the backend.

```
python ml_models/disease/prepare_images.py
python ml_models/disease/train.py --name final
python ml_models/disease/test_and_export.py --name final --validation-only
python ml_models/disease/test_and_export.py --name final
```

Compare models with `--validation-only`. The last command reads the test photos, so run it once, for the chosen model.

## How the test stays honest

- Photos of the same leaf, and photos that look the same, are never in both training and test.
- The certainty limit and the choice of model come from validation photos only.
- Laboratory and field results are reported separately. Laboratory results say little about photos from a farm.
