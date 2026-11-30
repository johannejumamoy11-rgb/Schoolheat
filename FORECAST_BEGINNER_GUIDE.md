# Forecast Beginner Guide

This file explains the live 30-minute SchoolHeat forecast in plain language, using the real code from `script.js`.

Open these files while reading:

- `script.js` — the actual forecast code
- `index.html` — the Forecast tab
- `tests/reading-source.test.js` — tests

GitHub links are pinned to commit `0ea8795`:

- `script.js`: https://github.com/johannejumamoy11-rgb/Schoolheat/blob/0ea8795/script.js
- `index.html`: https://github.com/johannejumamoy11-rgb/Schoolheat/blob/0ea8795/index.html#L798-L835
- tests: https://github.com/johannejumamoy11-rgb/Schoolheat/blob/0ea8795/tests/reading-source.test.js

---

# The shortest version

```text
The app takes real saved heat-index readings.
It builds inputs from the current value, older values, and time of day.
It trains Random Forest, XGBoost-style, and LightGBM-style models.
Each model learns: “what usually happens 30 minutes later?”
The app tests them on later readings it did not train on.
It compares them using RMSE and MAPE.
It picks the best by RMSE.
It shows the predicted °C value and 4H status.
```

For your study, remember only:

- **RMSE** — big mistakes hurt more; lower is better
- **MAPE** — average percent mistake; lower is better

---

# The full trip through the code

```text
Forecast tab opened
   → drawForecastChart()
   → buildForecastComparison()
   → getMinuteForecastHistory()
   → getForecastFeatures()
   → getForecastExamples()
   → fitForecastModel()
   → predictForecastValue()
   → evaluateForecastModels()
   → getBestForecastModel()
   → draw chart and cards
```

---

## 1. When does it start?

`script.js` checks the current tab:

```js
if (this.currentTab === 'forecast') this.drawForecastChart();
```

That calls:

```js
async drawForecastChart() {
  const canvas = document.getElementById('forecast-chart');
  ...
  modelResult = await this.buildForecastComparison();
}
```

So the main manager is:

```js
buildForecastComparison()
```

---

## 2. The three models

Near line 415 in `script.js`:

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

Only these three models are trained.

| Model | Plain meaning |
|---|---|
| Random Forest | Many small trees average their answers |
| XGBoost-style | Trees are added one by one to fix earlier mistakes |
| LightGBM-style | Trees grow leaf-by-leaf |

---

## 3. What data does the model see?

The model sees only seven inputs.

```js
getForecastFeatures(history, minute) {
  const current = this.getForecastValueAtOrBeforeMinute(history, minute);
  const lag5    = this.getForecastValueAtOrBeforeMinute(history, minute - 5);
  const lag15   = this.getForecastValueAtOrBeforeMinute(history, minute - 15);
  const lag30   = this.getForecastValueAtOrBeforeMinute(history, minute - 30);

  if ([current, lag5, lag15, lag30].some(value => !Number.isFinite(value))) return null;

  const date = new Date(minute * 60000);
  const minuteOfDay = (date.getHours() * 60 + date.getMinutes()) / 1440 * Math.PI * 2;

  return [
    (current - 30) / 10,
    (lag5 - 30) / 10,
    (lag15 - 30) / 10,
    (lag30 - 30) / 10,
    (current - lag15) / 10,
    Math.sin(minuteOfDay),
    Math.cos(minuteOfDay)
  ];
}
```

Plain meaning:

| Input | Why |
|---|---|
| current | Latest known heat index |
| 5 minutes ago | Short-term movement |
| 15 minutes ago | Medium-term movement |
| 30 minutes ago | Longer recent pattern |
| current − 15 minutes ago | Direction and speed of change |
| `sin(time)` | Time-of-day cycle |
| `cos(time)` | Time-of-day cycle |

Why `sin` and `cos`?

Because time is a circle. 11:59 PM and 12:01 AM are close together. Plain numbers `1439` and `1` look far apart, but `sin`/`cos` lets the model understand they are near each other.

---

## 4. What answer is the model learning?

```js
getForecastExamples(history, byMinute) {
  return history.flatMap(point => {
    const features = this.getForecastFeatures(byMinute, point.minute);
    const current = this.getForecastValueAtOrBeforeMinute(byMinute, point.minute);
    const future = this.getForecastValueAtMinute(byMinute, point.minute + 30);

    if (!features || !Number.isFinite(current) || !Number.isFinite(future)) return [];

    return [{
      minute: point.minute,
      current,
      actual: future,
      target: (future - current) / 10,
      features
    }];
  });
}
```

This is the most important part.

The model does **not** directly predict the future temperature. It predicts the **change**.

### Concrete example

| Time | Heat index |
|---|---|
| 7:30 | 30°C |
| 7:45 | 31°C |
| 7:55 | 31.5°C |
| 8:00 | 32°C |
| 8:30 | 34°C |

At 8:00, the app creates:

```text
INPUTS:
  current = 32
  5 minutes ago = 31.5
  15 minutes ago = 31
  30 minutes ago = 30
  + time of day

ANSWER:
  future at 8:30 = 34
  change = 34 - 32 = +2°C
  target = 2 / 10 = 0.2
```

The model learns:

> “For this pattern, the heat index goes up about 2°C after 30 minutes.”

---

## 5. Why divide by 10?

This line:

```js
target: (future - current) / 10
```

and later:

```js
return current + boundedDelta * 10;
```

The model works with a smaller number like `0.2` instead of `2`.

Smaller numbers are easier for the tree-building code. After prediction, the app multiplies by 10 to return to degrees Celsius.

---

## 6. Choosing a trainer

```js
fitForecastModel(modelName, examples, seed) {
  const features = examples.map(example => example.features);
  const targets = examples.map(example => example.target);

  if (modelName === 'xgboost-style') {
    return this.trainGradientBoostedTrees(features, targets);
  }

  if (modelName === 'lightgbm-style') {
    return this.trainLeafwiseGradientBoostedTrees(features, targets);
  }

  return this.trainRandomForest(features, targets, seed);
}
```

Plain meaning:

```text
if XGBoost-style    → use boosted tree trainer
if LightGBM-style   → use leaf-wise tree trainer
otherwise           → use Random Forest trainer
```

---

## 7. What is a decision tree?

A decision tree is a series of yes/no questions.

```text
Is current heat index above 32?
   yes → Was lag15 above 31?
            yes → answer +0.3
            no  → answer +0.1
   no  → Is it afternoon?
            yes → answer +0.2
            no  → answer 0
```

Building one tree:

```js
makeRegressionTree(features, targets, depth, maxDepth, minLeaf, randomFeatureCount, random) {
  const mean = targets.reduce((sum, value) => sum + value, 0) / targets.length;
  const leaf = { value: mean };

  if (depth >= maxDepth || targets.length < minLeaf * 2) return leaf;
  ...
  return {
    feature: best.feature,
    threshold: best.threshold,
    left: child(best.left),
    right: child(best.right)
  };
}
```

Using one tree:

```js
predictRegressionTree(tree, features) {
  if (tree.value !== undefined) return tree.value;
  return this.predictRegressionTree(
    features[tree.feature] <= tree.threshold ? tree.left : tree.right,
    features
  );
}
```

It keeps going left or right until it reaches a leaf with an answer.

---

## 8. Random Forest

```js
trainRandomForest(features, targets, seed) {
  const random = this.createSeededRandom(seed);
  const featureCount = Math.max(1, Math.ceil(Math.sqrt(features[0].length)));
  const trees = Array.from({ length: 32 }, () => {
    const sampleFeatures = [], sampleTargets = [];
    for (let i = 0; i < features.length; i++) {
      const index = Math.floor(random() * features.length);
      sampleFeatures.push(features[index]);
      sampleTargets.push(targets[index]);
    }
    return this.makeRegressionTree(sampleFeatures, sampleTargets, 0, 3, 2, featureCount, random);
  });
  return row => trees.reduce((sum, tree) => sum + this.predictRegressionTree(tree, row), 0) / trees.length;
}
```

Plain meaning:

1. Make 32 trees.
2. Each tree sees a random sample of the training rows.
3. Each tree gives an answer.
4. Average all 32 answers.

---

## 9. Turning the answer back into °C

```js
predictForecastValue(predict, features, current, examples) {
  const targets = examples.map(example => example.target);
  const predictedDelta = predict(features);
  const boundedDelta = Math.max(
    Math.min(...targets),
    Math.min(Math.max(...targets), predictedDelta)
  );
  return current + boundedDelta * 10;
}
```

Example:

```text
current = 32°C
model predicts change = 0.18
bounded change stays 0.18
forecast = 32 + 0.18 * 10 = 33.8°C
```

The `boundedDelta` line prevents extreme predictions outside the range seen in training.

---

## 10. How the app tests honestly

The app uses walk-forward testing.

```text
Train on early readings → test on a later reading
Train on more readings  → test on another later reading
Train on more readings  → test on another later reading
```

It never trains on the answer it is testing.

This code makes sure the training rows are older than the test row:

```js
while (trainingEnd < examples.length && examples[trainingEnd].minute + 32 <= example.minute) {
  trainingEnd++;
}
const training = examples.slice(Math.max(0, trainingEnd - 120), trainingEnd);
```

This requires enough training data:

```js
if (training.length >= 12) candidates.push({ example, training });
```

This keeps test cases from overlapping:

```js
if (validationFolds.every(fold => fold.example.minute - candidate.example.minute >= 30)) {
  validationFolds.push(candidate);
}
```

---

## 11. The only metrics to remember

Remember only these two:

| Metric | Simple meaning |
|---|---|
| RMSE | Big mistakes hurt more. Lower is better. |
| MAPE | Average percent mistake. Lower is better. |

The app chooses the best model using RMSE:

```js
.sort((a, b) => a[1].rmse - b[1].rmse)
```

That is inside:

```js
getBestForecastModel(modelResult) {
  const scoredModels = Object.entries(modelResult.metrics)
    .filter(([name, metric]) =>
      FORECAST_CANDIDATE_MODELS.includes(name) &&
      metric.samples >= 10 &&
      Number.isFinite(metric.rmse))
    .sort((a, b) => a[1].rmse - b[1].rmse);

  const name = scoredModels[0]?.[0] || 'random-forest';

  return {
    name,
    label: FORECAST_MODEL_LABELS[name],
    result: modelResult.models[name],
    metric: scoredModels[0]?.[1] || null
  };
}
```

Meaning:

1. Look only at the three real models.
2. Require at least 10 test samples.
3. Sort by RMSE.
4. Pick the first one.

---

## 12. The manager function

```js
buildForecastComparison()
```

This function does the whole job:

```js
const examples = this.getForecastExamples(history, byMinute);
const training = examples.slice(-180);

for (const modelName of FORECAST_CANDIDATE_MODELS) {
  const predict = this.fitForecastModel(modelName, training, seed);
  const value = this.predictForecastValue(predict, modelFeatures, current.value, training);
  models[modelName] = { value, status: this.getStatus(value) };
}

const result = {
  location,
  current,
  date: new Date((current.minute + 30) * 60000),
  models,
  metrics: await this.evaluateForecastModels(examples)
};
```

Plain meaning:

1. Build training examples.
2. Use the most recent 180 examples.
3. Train all three models.
4. Predict 30 minutes ahead.
5. Evaluate using RMSE and MAPE.
6. Return the result to the chart.

---

# How to trace it yourself

Open `script.js` and search for these names in order:

1. `FORECAST_CANDIDATE_MODELS`
2. `getForecastFeatures`
3. `getForecastExamples`
4. `fitForecastModel`
5. `predictForecastValue`
6. `evaluateForecastModels`
7. `buildForecastComparison`
8. `getBestForecastModel`
9. `drawForecastChart`

If you understand those nine things, you understand the forecast.

---

# Remember this

```text
INPUTS:
  current, 5 min ago, 15 min ago, 30 min ago, change, time of day

ANSWER LEARNED:
  change in heat index after 30 minutes

MODELS:
  Random Forest, XGBoost-style, LightGBM-style

TEST:
  walk-forward, future data not used for training

METRICS:
  RMSE and MAPE only

FINAL CHOICE:
  lowest RMSE
```

The forecast is an estimate from patterns in saved non-demo readings. It is not a measured future sensor value.
