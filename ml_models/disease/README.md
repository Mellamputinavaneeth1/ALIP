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

Two models were compared on 31 December 2026: 40% field photos in training (138 of 230 field validation photos right) and 65% (144 of 230). The second was chosen. The difference is small and can be chance.

## Result

| | Laboratory test | Field test |
|---|---|---|
| Photos of our crops | 2,995 | 128 |
| Plain model, all 20 classes | 98.4% | 56.3% |
| App, crop chosen: got an answer | 99.9% | 89.1% |
| App, crop chosen: right when answered | 98.6% | **68.4%** (78 of 114) |
| Leaves of other plants refused | 99.5% (267 photos) | 98.8% (108 photos) |

- The field result is below the 70% that the plan asks for. So the app says "This may be" for every result and names no products.
- No field test photos exist for healthy corn, healthy potato, target spot and spider mites.
- "Other plants" means leaves. The model never saw pictures without leaves, and can give a chart or a logo a disease name. The app refuses only plain pictures.

## How the test stays honest

- Photos of the same leaf, and photos that look the same, are never in both training and test.
- The certainty limit and the choice of model come from validation photos only.
- Laboratory and field results are reported separately. Laboratory results say little about photos from a farm.
