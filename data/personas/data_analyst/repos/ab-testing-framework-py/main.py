import scipy.stats as stats
def calculate_p_value(control, variant):
    return stats.ttest_ind(control, variant).pvalue