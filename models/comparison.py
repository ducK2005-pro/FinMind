"""Population allocation for controlled A/B comparisons."""

def comparison_group_counts(count, share):
    """Fix FOMO share and divide the remaining investors equally for A/B."""
    fomo = round(count * share)
    base, remainder = divmod(count - fomo, 4)
    return (fomo, *(base + int(i < remainder) for i in range(4)))


