"""Shared functions for the Smart Meter Theft Watchdog (see ROADMAP.md).

Every function here is a contract between Student A and Student B: keep the
inputs and outputs exactly as documented, and neither of us blocks the other.

    preprocessing.clean()            Student A   due Day 3
    preprocessing.is_active()        Student A   due Day 5
    split.make_split()               Student B   due Day 3
    evaluation.evaluate()            Student B   due Day 3
    features_level.features_level()                        Student A   due Day 5
    features_consumption_drop.features_consumption_drop()  Student B   due Day 5
    features.build_features()                              together    due Day 5
    predict.predict()                winner      due Day 8

Using them from a notebook in notebooks/:

    import sys
    sys.path.append("..")          # make the project root importable
    from src.preprocessing import clean
"""
