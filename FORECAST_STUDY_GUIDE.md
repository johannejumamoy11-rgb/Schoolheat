# SchoolHeat Forecast Study Guide

This guide explains the **30-minute heat-index forecast** used by the SchoolHeat app.

If you want a simpler explanation first, read [`FORECAST_BEGINNER_GUIDE.md`](FORECAST_BEGINNER_GUIDE.md).

The running app calculates its forecast in **`script.js`**. The Python workflow in `scripts/generate_forecast.py` is separate and is used for the CSV/research workflow, not for the live prediction shown in the Forecast tab.

---

## 1. Big picture

```text
Saved non-demo readings
        ↓
getMinuteForecastHistory()
        ↓
getForecastFeatures()      ← current, lag 5, lag 15, lag 30, time of day
        ↓
getForecastExamples()      ← target = heat index 30 minutes later
        ↓
fitForecastModel()         ← Random Forest / XGBoost-style / LightGBM-style
        ↓
predictForecastValue()     ← change → final °C value
        ↓
evaluateForecastModels()   ← walk-forward RMSE and MAPE
        ↓
getBestForecastModel()     ← lowest holdout RMSE
        ↓
drawForecastChart()        ← chart + comparison text
```

The forecast is an **estimate**, not a future sensor measurement.

---

## 2. Files to read

| File | What to look for |
|---|---|
| `index.html` | Forecast tab, canvas, comparison panel |
| `script.js` | All forecast logic and model code |
| `locales.js` | Translated forecast text |
| `tests/reading-source.test.js` | Behavior tests for forecast/History/upload |
| `scripts/generate_forecast.py` | Separate Python CSV workflow |
| `forecast.json` | Published dataset from the Python workflow |

GitHub links are pinned to commit `33cad17`:

- `index.html`: https://github.com/johannejumamoy11-rgb/Schoolheat/blob/33cad17/index.html
- `script.js`: https://github.com/johannejumamoy11-rgb/Schoolheat/blob/33cad17/script.js
- tests: https://github.com/johannejumamoy11-rgb/Schoolheat/blob/33cad17/tests/reading-source.test.js
- Python workflow: https://github.com/johannejumamoy11-rgb/Schoolheat/blob/33cad17/scripts/generate_forecast.py

---

## 3. Recommended reading order

Read these sections in order. Line numbers are from commit `33cad17` and may shift slightly after later edits.

### Step 1 — See the UI

`index.html`, lines ~798–835  
https://github.com/johannejumamoy11-rgb/Schoolheat/blob/33cad17/index.html#L798-L835

Find these IDs:

```html
<section class="tab-panel" id="tab-forecast">
<canvas id="forecast-chart" ...></canvas>
<div class="forecast-comparison" id="forecast-comparison" ...></div>
```

These are the HTML elements the JavaScript fills.

---

### Step 2 — Model settings

`script.js`, lines ~415–426  
https://github.com/johannejumamoy11-rgb/Schoolheat/blob/33cad17/script.js#L415-L426

```js
const FORECAST_CANDIDATE_MODELS = [
  'random-forest',
  'xgboost-style',
  'lightgbm-style'
];

const FORECAST_MODEL_LABELS = {
  'random-forest': 'Random Forest',
  'xgboost-style': 'XGBoost',
  'lightgbm-style': 'LightGBM'
};
```

Only these three models are evaluated. Model selection uses holdout RMSE.

---

### Step 3 — Build features

`script.js`, lines ~4817–4856  
https://github.com/johannejumamoy11-rgb/Schoolheat/blob/33cad17/script.js#L4817-L4856

The model receives seven inputs:

```js
return [
  (current - 30) / 10,
  (lag5 - 30) / 10,
  (lag15 - 30) / 10,
  (lag30 - 30) / 10,
  (current - lag15) / 10,
  Math.sin(minuteOfDay),
  Math.cos(minuteOfDay)
];
```

Meaning:

| Input | Why it is used |
|---|---|
| current | Latest known heat index |
| lag 5 | Short-term movement |
| lag 15 | Medium-term movement |
| lag 30 | Longer recent pattern |
| current − lag15 | Direction and speed of change |
| sin(time) | Time-of-day cycle |
| cos(time) | Time-of-day cycle |

`sin` and `cos` let the model understand that 23:00 and 01:00 are close together.

---

### Step 4 — Build training examples

`script.js`, lines ~5132–5158  
https://github.com/johannejumamoy11-rgb/Schoolheat/blob/33cad17/script.js#L5132-L5158

```js
const future = this.getForecastValueAtMinute(byMinute, point.minute + 30);

return [{
  minute: point.minute,
  current,
  actual: future,
  target: (future - current) / 10,
  features
}];
```

Important idea: the model predicts a **change**, not the final temperature.

```js
target = (future - current) / 10
```

Dividing by 10 keeps the target small. Later:

```js
return current + boundedDelta * 10;
```

---

### Step 5 — Tree and forest code

`script.js`, lines ~4909–4977  
https://github.com/johannejumamoy11-rgb/Schoolheat/blob/33cad17/script.js#L4909-L4977

Study these methods:

| Method | Purpose |
|---|---|
| `makeRegressionTree()` | Builds one decision tree |
| `predictRegressionTree()` | Follows splits to a leaf value |
| `createSeededRandom()` | Makes results repeatable |
| `trainRandomForest()` | Builds 32 trees and averages them |

Random Forest settings in this app:

- 32 trees
- maximum depth 3
- minimum 2 samples per leaf
- random subset of features per split

---

### Step 6 — Boosted-tree styles

`script.js`, lines ~4979–5122  
https://github.com/johannejumamoy11-rgb/Schoolheat/blob/33cad17/script.js#L4979-L5122

| Method | Purpose |
|---|---|
| `trainGradientBoostedTrees()` | XGBoost-style: 24 rounds, depth 2, learning rate 0.12 |
| `trainLeafwiseGradientBoostedTrees()` | LightGBM-style: 16 rounds, 6 leaves, learning rate 0.08 |
| `makeLeafwiseGradientTree()` | Leaf-wise splitting logic |
| `makeGradientBoostTree()` | Depth-wise splitting logic |

Each round learns from the previous errors.

---

### Step 7 — Choose and run a model

`script.js`, lines ~5124–5158  
https://github.com/johannejumamoy11-rgb/Schoolheat/blob/33cad17/script.js#L5124-L5158

```js
fitForecastModel(modelName, examples, seed)
```

Chooses the trainer.

```js
predictForecastValue(predict, features, current, examples)
```

Converts predicted change into a final heat-index value and clamps it to the training range.

---

### Step 8 — Validate

`script.js`, lines ~5160–5240  
https://github.com/johannejumamoy11-rgb/Schoolheat/blob/33cad17/script.js#L5160-L5240

This is walk-forward validation:

- train on earlier readings
- test on later readings
- at most 30 holdouts
- holdouts at least 30 minutes apart
- at least 12 training examples
- at least 10 holdouts before declaring a best model

For this study, remember only these two metrics:

| Metric | Meaning |
|---|---|
| RMSE | Penalizes large errors more; primary selection metric |
| MAPE | Percentage error; skips zero actuals |

---

### Step 9 — Orchestrate

`script.js`, lines ~5265–5328  
https://github.com/johannejumamoy11-rgb/Schoolheat/blob/33cad17/script.js#L5265-L5328

```js
buildForecastComparison()
```

Does the full job:

1. build training examples
2. train each model
3. make predictions
4. evaluate all models
5. cache the result

```js
getBestForecastModel()
```

Selects the model with the lowest holdout RMSE.

---

### Step 10 — Render

`script.js`, lines ~5344–5585  
https://github.com/johannejumamoy11-rgb/Schoolheat/blob/33cad17/script.js#L5344-L5585

`drawForecastChart()` fills:

- the chart
- the forecast card
- the comparison text
- the selected-model label

---

## 4. Function reference

| Function | Short description |
|---|---|
| `getForecastValueAtMinute()` | Finds a recorded value near a minute |
| `getForecastValueAtOrBeforeMinute()` | Finds latest value at/before a minute |
| `getForecastFeatures()` | Builds the 7 model inputs |
| `getForecastExamples()` | Builds 30-minute training rows |
| `makeRegressionTree()` | Builds a regression tree |
| `predictRegressionTree()` | Predicts with a tree |
| `trainRandomForest()` | Trains 32 trees |
| `trainGradientBoostedTrees()` | XGBoost-style trainer |
| `trainLeafwiseGradientBoostedTrees()` | LightGBM-style trainer |
| `fitForecastModel()` | Dispatches to the selected trainer |
| `predictForecastValue()` | Converts change to °C |
| `evaluateForecastModels()` | Walk-forward validation |
| `buildForecastComparison()` | Builds the full forecast result |
| `getBestForecastModel()` | Selects best model by RMSE |
| `drawForecastChart()` | Displays the result |

---

## 5. Important design choices

### Why predict a change?

The app predicts:

```js
future - current
```

instead of the final value. This usually gives a smaller, easier target.

### Why divide by 10?

```js
target: (future - current) / 10
```

The models work with small numbers, then the app multiplies by 10 to return to °C.

### Why RMSE and MAPE?

RMSE punishes large mistakes more strongly. MAPE shows error as a percentage. These are the two metrics to remember for this study.

### Why holdouts?

The model must be tested on later data it did not train on. This gives a more honest estimate than checking its training error.

### Why exclude demo readings?

Demo readings are generated by the app for preview. They are not real sensor observations, so they are excluded from training and validation.

---

## 6. Hands-on exercises

1. Open `script.js` and find `FORECAST_CANDIDATE_MODELS`. Confirm there are exactly three models.
2. In `getForecastFeatures()`, count the seven returned values.
3. In `getForecastExamples()`, find `point.minute + 30`. That is the 30-minute horizon.
4. In `evaluateForecastModels()`, find `validationFolds.length < 30`.
5. In `getBestForecastModel()`, find the sort by `rmse`.
6. Run the tests:

```bash
node --test tests/*.test.js
```

Expected: **43 tests pass**.

---

## 7. Common questions

### Is this the Python forecast?

No. The live app forecast is the JavaScript code in `script.js`. The Python file is for the separate CSV publishing workflow.

### Does it use official XGBoost or LightGBM libraries?

No. Those names describe the training styles implemented directly in `script.js`.

### Is `forecast.json` the live prediction?

No. `forecast.json` is a published dataset from the Python workflow. The Forecast tab’s live 30-minute prediction comes from the JavaScript code.

### Can one reading produce a forecast?

No. The app needs eligible, non-demo, same-location data and enough complete examples before it shows a prediction.

---

## 8. Safe places to experiment

If you want to study by changing things, copy the repository first. Good experiments:

- change the number of Random Forest trees
- change `learningRate`
- change `maxLeaves`
- change the number of holdouts
- print `modelResult.metrics` to the console

Always run:

```bash
node --test tests/*.test.js
```

after changing code.

---

## 9. Summary

The most important idea is:

> The app learns from saved non-demo readings, predicts the heat-index change 30 minutes ahead with three tree-based models, validates them on later unseen readings using RMSE and MAPE, and selects the model with the lowest holdout RMSE.

Start with `getForecastFeatures()`, then `getForecastExamples()`, then `evaluateForecastModels()`. Those three methods explain most of the design.
