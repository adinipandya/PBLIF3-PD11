# NutriRec AI - Evaluation Summary

## Scope

Food recommendation using Content-Based Filtering
and exploratory Hybrid Random Forest.

## Architecture

- FastAPI backend.
- Content-Based Filtering.
- Random Forest rating prediction.
- Hybrid ranking with alpha 0.5.
- Top-3 recommendations.
- Deterministic allergen filtering.
- Stateless recommendation API.
- Six AI domain database tables.

## Evaluation

Classification and offline ranking evaluations
have been conducted using grouped data splitting.

Random Forest has not outperformed the dummy
classification baseline.

Hybrid improves selected ranking metrics compared
with Content-Based Filtering, but does not
outperform every evaluated method on all metrics.

## Limitations

The model is exploratory and intended for academic
demonstration.

Allergen verification remains incomplete.
Recommendations do not guarantee consumption safety.

Research datasets and trained model artifacts
are managed separately from public source code.

Deployment requires separately authorized artifacts.

## Functional Testing

Backend functionality, API contracts, database
migrations and integration have been tested.

See the project API documentation for integration.
