def train_core(x, y):
    from sklearn.tree import DecisionTreeClassifier
    return DecisionTreeClassifier(max_depth=4, min_samples_leaf=7, random_state=13).fit(x, y)

def model_value(model, x, ref):
    return model.predict_proba(x)[0, 1]
