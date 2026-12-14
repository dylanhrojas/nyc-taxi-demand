# Forecasting

## Rules

- Forecast horizon: 24h
- Origin: each day at 00:00
- Available data: Only before origin
- Lag rules: No lags lower than 24h. Moving averages must also finish before origin

## Folds

- Expanding-window backtest, never a random split
- All dates are in 2025
- The model is trained once per fold
- Each test month is forecast one day at a time, using the data available at that day's origin

| Fold | Training            | Test      |
|------|---------------------|-----------|
| 1    | January – August    | September |
| 2    | January – September | October   |
| 3    | January – October   | November  |
| 4    | January – November  | December  |
