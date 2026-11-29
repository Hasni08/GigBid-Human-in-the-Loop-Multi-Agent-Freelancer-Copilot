import xgboost as xgb
def train_churn_model(X, y):
    return xgb.XGBClassifier(n_estimators=300, max_depth=6).fit(X, y)