import pandas as pd
import numpy as np


def extract_level(space_ids: pd.Series) -> pd.Series:
    """
    Optimized level extraction function - uses vectorized operations
    """
    # use str methods for vectorized operations
    # split room name by '-' (K-C27-116)
    split_columns = space_ids.str.split("-", expand=True)

    # get level from room name
    level = split_columns[2]

    # use numpy.where for vectorized conditional judgment
    result = np.where(
        level.str.startswith("G") & ~level.str.startswith("LG"),
        "G",
        np.where(
            level.str.startswith("LG"),
            "LG",
            np.where(
                level.str.startswith("L") & (level.str.len() > 1),
                level,
                np.where(
                    level.str[0].str.isdigit(),
                    level.str[0].apply(
                        lambda x: f"L{x}" if x.isdigit() and 1 <= int(
                            x) <= 6 else "Unknown"
                    ),
                    "Unknown"
                )
            )
        )
    )

    return pd.Series(result, index=space_ids.index)
