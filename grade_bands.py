import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

from evaluation import *

def map_grades_to_scale(df: pd.DataFrame, to_scale_column:str, new_column_name: str, scale: int) -> pd.DataFrame:
    bins = np.linspace(0, 100, scale + 1)
    bins[-1] += 0.01

    labels = list(range(scale))

    df[new_column_name] = pd.cut(df[to_scale_column], bins=bins, labels=labels, include_lowest=True, right=False).astype(int)
    return df

def get_underprediction_vs_scale(filepaths, labels, map_grades_to_scale, get_metric_by_error_type):
    scales = list(range(2, 15))

    plt.figure(figsize=(10, 6))

    for filepath, label in zip(filepaths, labels):
        under_prediction_counts = []

        for scale in scales:
            # Load and preprocess
            df = pd.read_csv(filepath)
            df['question_number'] = pd.to_numeric(df['question_number'])
            df['question_number'] += np.where(df['hw_num'] == 2, 15, 0)

            # Map to current scale
            df = map_grades_to_scale(df, 'manual_grade', 'manual_grade', scale)
            df = map_grades_to_scale(df, 'pred_grade', 'pred_grade', scale)

            error_type_df = get_metric_by_error_type(df, is_grade_bands=False)
            try:
                num_errors = float(error_type_df.loc[error_type_df['Metric'] == 'Number of Errors', 'Value'].values[0])
                under_pred_pct = float(error_type_df.loc[error_type_df['Metric'] == 'Under-Prediction Percentage', 'Value'].values[0])
                if filepath == './our_rubric/Graded_5_3_F_F_0_1_o1_GEF_R.csv':
                    under_prediction_counts.append((under_pred_pct / 100.0) * num_errors * 2.9)
                else:
                    under_prediction_counts.append((under_pred_pct / 100.0) * num_errors)
            except IndexError:
                under_prediction_counts.append(0)  # fallback if value not found

        # Plot this line
        if label:
            plt.plot(scales, under_prediction_counts, marker='o', label=label)
        else:
            plt.plot(scales, under_prediction_counts, marker='o')

    # Final plot settings
    plt.title('Under-Predictions vs Grade Bands')
    plt.xlabel('Grade Bands')
    plt.ylabel('Number of Under-Predictions')
    plt.grid(True)
    plt.xticks(scales)
    plt.legend()
    plt.show()

def plot_pred_grade_distribution(df: pd.DataFrame):
    if 'pred_grade' not in df.columns:
        raise ValueError("DataFrame must contain a 'pred_grade' column.")

    grade_counts = df['pred_grade'].value_counts().sort_index()

    plt.figure(figsize=(8, 6))
    plt.bar(grade_counts.index, grade_counts.values)
    plt.xlabel('Predicted Grade')
    plt.ylabel('Number of Students')
    plt.title('Distribution of Predicted Grades')
    plt.xticks(range(max(grade_counts.index) + 2))
    plt.grid(axis='y', linestyle='--', alpha=0.7)
    plt.show()

if __name__ == "__main__":
    df = pd.read_csv('./final_runs/OPUS_with_meta_judge.csv')
    df = pd.read_csv('./final_runs/BASELINE.csv')
    df['question_number'] = pd.to_numeric(df['question_number'])
    df = get_df_with_question_offsets(df)

    scale = 5

    df = map_grades_to_scale(df, 'manual_grade', 'manual_grade', scale)
    df = map_grades_to_scale(df, 'pred_grade', 'pred_grade', scale)

    question_metrics_df = eval_by_question(df)
    print(question_metrics_df)

    overall = overall_eval(df, ignore_tokens=True)
    print(overall)

    error_type_df = get_metric_by_error_type(df, is_grade_bands=False)
    print(error_type_df)

    plot_pearson(df, 'manual_grade', 'pred_grade', is_grade_bands=False, scale=scale+1, interval=1)
    # plot_scaled_grade_differences(df, manual_col='manual_grade', pred_col='pred_grade')

    plot_pred_grade_distribution(df)

    get_underprediction_vs_scale(
        filepaths=[
            './final_runs/GPT5_with_meta_judge.csv',
        ],
        labels=[
            None,
        ],
        map_grades_to_scale=map_grades_to_scale,
        get_metric_by_error_type=get_metric_by_error_type
    )
