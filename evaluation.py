import math

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats
from scipy.stats import ttest_rel, wilcoxon, shapiro

def get_df_with_question_offsets(df: pd.DataFrame) -> pd.DataFrame:
    unique_counts = (
        df.groupby('hw_num')['question_number']
        .nunique()
        .sort_index()
    )
    offsets = unique_counts.shift(fill_value=0).cumsum()
    df['question_number'] += df['hw_num'].map(offsets)
    return df

def eval_by_question(df, pred_grade_col:str='pred_grade'):
    results = {
        'question_number': [],
        'num_of_student_queries': [],
        'MAE': [],
        'RMSE': [],
        'NRMSE': [],
        'Pearson': [],
    }

    # Iterate over each question group and calculate metrics
    grouped = df.groupby('question_number')
    for question, group in grouped:
        # Get relevant values
        actual = group['manual_grade'].values
        predicted = group[pred_grade_col].values

        # MAE, RMSE
        mae = np.mean(np.abs(actual - predicted))
        rmse = np.sqrt(np.mean((actual - predicted) ** 2))

        # NRMSE
        if np.max(actual) - np.min(actual) != 0:
            nrmse = rmse / (np.max(actual) - np.min(actual))
        else:
            nrmse = np.nan

        # Pearson
        if len(actual) > 1:
            pearson_corr, _ = stats.pearsonr(actual, predicted)
        else:
            pearson_corr = np.nan
        

        # Append results
        results['question_number'].append(question)
        results['num_of_student_queries'].append(len(group))
        results['MAE'].append(mae)
        results['RMSE'].append(rmse)
        results['NRMSE'].append(nrmse)
        results['Pearson'].append(pearson_corr)

    # Convert results to DataFrame
    results_by_question_df = pd.DataFrame(results)
    return results_by_question_df

def overall_eval(df, ignore_tokens:bool=False, pred_grade_col:str='pred_grade'):
    # Get relevant values
    actual = df['manual_grade'].values
    predicted = df[pred_grade_col].values

    if not ignore_tokens:
        input_tokens = df['input_tokens'].values
        output_tokens = df['output_tokens'].values
        cached_tokens = df['cached_tokens'].values
        total_tokens = df['total_tokens'].values
    
    # MAE, RMSE
    overall_mae = np.mean(np.abs(actual - predicted))
    overall_rmse = np.sqrt(np.mean((actual - predicted) ** 2))

    # NRMSE
    if np.max(actual) - np.min(actual) != 0:
        overall_nrmse = overall_rmse / (np.max(actual) - np.min(actual))
    else:
        overall_nrmse = np.nan

    # Pearson
    if len(actual) > 1:
        overall_pearson_corr, _ = stats.pearsonr(actual, predicted)
    else:
        overall_pearson_corr = np.nan
    
    # Tokens
    if not ignore_tokens:
        summed_total_tokens = np.sum(total_tokens)
        summed_cached_tokens = np.sum(cached_tokens)
        summed_output_tokens = np.sum(output_tokens)
        summed_input_tokens = np.sum(input_tokens)

    # Create a dictionary for overall metrics
    overall_metrics = {
        'MAE': overall_mae,
        'RMSE': overall_rmse,
        'NRMSE': overall_nrmse,
        'Pearson': overall_pearson_corr,
        'summed_total_tokens': summed_total_tokens if not ignore_tokens else 0,
        'summed_cached_tokens': summed_cached_tokens if not ignore_tokens else 0,
        'summed_output_tokens': summed_output_tokens if not ignore_tokens else 0,
        'summed_input_tokens': summed_input_tokens if not ignore_tokens else 0
    }
    df = pd.DataFrame(overall_metrics.items(), columns=["Metric", "Value"])
    df["Value"] = df["Value"].apply(lambda x: round(x, 3))
    return df
    
def plot_pearson(df, actual_grade, pred_grade, is_grade_bands:bool=False, scale:int=110, interval:int=10):
    plt.figure(figsize=(8, 6))

    df = df.round(2)
    if is_grade_bands:
        df['grade_band_lower'] = (np.floor((df[actual_grade] - 1) / 10) * 10 + 1).clip(lower=0)
        df['grade_band_higher'] = df['grade_band_lower'] + 9

        df['grade_band_lower'] = df['grade_band_lower'].replace(1, 0)
        df['grade_band_higher'] = df['grade_band_higher'].replace(9, 10)

        pred_less = df[df[pred_grade] < df['grade_band_lower']]
        pred_correct = df[(df[pred_grade] >= df['grade_band_lower']) & (df[pred_grade] <= df['grade_band_higher'])]
        pred_more = df[df[pred_grade] > df['grade_band_higher']]
    else:
        pred_less = df[df[pred_grade] < df[actual_grade]]
        pred_correct = df[df[pred_grade] == df[actual_grade]]
        pred_more = df[df[pred_grade] > df[actual_grade]]

    plt.scatter(pred_less[actual_grade], pred_less[pred_grade], label='Predicted Lesser than Actual Grade', alpha=0.7, color='blue', marker="+")
    plt.scatter(pred_correct[actual_grade], pred_correct[pred_grade], label='Predicted Same as Actual Grade', alpha=0.7, color='green')
    plt.scatter(pred_more[actual_grade], pred_more[pred_grade], label='Predicted Greater than Actual Grade', alpha=0.7, color='red', marker='*')

    for i, row in df.iterrows():
        plt.text(row[actual_grade], row[pred_grade], str(row['qpair_id']), fontsize=8, ha='right', va='bottom', alpha=0.7)

    plt.xlim(0, scale)
    plt.ylim(0, scale)
    ticks = range(0, scale, interval)
    plt.xticks(ticks)
    plt.yticks(ticks)

    if not is_grade_bands:
        plt.axline((0, 0), slope=1, color='green', label='Perfect Prediction')
    
    plt.xlabel('Actual Grade')
    plt.ylabel('Predicted Grade')
    plt.title('Scatter Plot of Predicted Grade vs Actual Grade')
    plt.grid(True, linestyle='--', alpha=0.6)
    plt.legend(title='Color')
    plt.show()

def find_cost(df):
    df = df.set_index("Metric").T

    df['summed_cached_tokens'] /= 1000000
    df['summed_output_tokens'] /= 1000000
    df['summed_input_tokens'] /= 1000000
    
    total_cost = (df['summed_cached_tokens'] * 0.125) +(df['summed_output_tokens'] * 10.00) + (df['summed_input_tokens'] * 1.25) # GPT 5
    return round(total_cost, 2), round(total_cost / (1 - df['NRMSE']), 3)

def get_metric_by_error_type(df, is_grade_bands:bool=False, pred_grade_col:str='pred_grade'):
    # Extract actual and predicted values
    if is_grade_bands:
        df['grade_band_lower'] = (np.floor((df['manual_grade'] - 1) / 10) * 10 + 1).clip(lower=0)
        df['grade_band_higher'] = df['grade_band_lower'] + 9
        df['grade_band_lower'] = df['grade_band_lower'].replace(1, 0)
        df['grade_band_higher'] = df['grade_band_higher'].replace(9, 10)

        actual_lower = df['grade_band_lower'].values
        actual_higher = df['grade_band_higher'].values
        predicted = df[pred_grade_col].values
        errors = np.zeros_like(predicted)
        under_mask = predicted < actual_lower
        errors[under_mask] = actual_lower[under_mask] - predicted[under_mask]
        over_mask = predicted > actual_higher
        errors[over_mask] = actual_higher[over_mask] - predicted[over_mask]
    else:
        actual = df['manual_grade'].values
        predicted = df[pred_grade_col].values
        errors = actual - predicted
    
    num_of_errors = len(errors[errors != 0])
    num_of_qp = len(errors)

    bias = -np.mean(errors)

    over_predictions = (errors < 0).sum()
    under_predictions = (errors > 0).sum()
    total_predictions_errors = (errors != 0).sum()

    under_prediction_percentage = (under_predictions / total_predictions_errors) * 100
    over_prediction_percentage = (over_predictions / total_predictions_errors) * 100

    under_errors = np.abs(errors[errors > 0])
    mau = np.sqrt(np.mean(under_errors ** 2)) if len(under_errors) > 0 else 0

    over_errors = np.abs(errors[errors < 0])
    mao = np.sqrt(np.mean(over_errors ** 2)) if len(over_errors) > 0 else 0

    # Store results in a dictionary
    metrics = {
        "Bias (Mean Error)": bias,
        "Number of Errors": num_of_errors,
        "Total Number of Query Pairs": num_of_qp,
        "Under-Prediction Percentage": under_prediction_percentage,
        "Over-Prediction Percentage": over_prediction_percentage,
        "RMSE Under-Prediction Error": mau,
        "RMSE Over-Prediction Error": mao
    }
    df =  pd.DataFrame(metrics.items(), columns=["Metric", "Value"])
    df["Value"] = df["Value"].apply(lambda x: round(x, 3))
    return df

def plot_grades_by_question(df, actual_grade, pred_grade):
     # Round and sort for consistency
    df = df.round(2)
    grouped = df.groupby(['hw_num', 'question_number'])
    n = len(grouped)

    # Grid size: square-ish
    ncols = math.ceil(math.sqrt(n))
    nrows = math.ceil(n / ncols)

    fig, axes = plt.subplots(nrows, ncols, figsize=(4*ncols, 4*nrows))
    axes = axes.flatten()

    for ax, ((hw, qnum), subdf) in zip(axes, grouped):
        # classify points
        pred_less = subdf[subdf[pred_grade] < subdf[actual_grade]]
        pred_correct = subdf[subdf[pred_grade] == subdf[actual_grade]]
        pred_more = subdf[subdf[pred_grade] > subdf[actual_grade]]

        # scatter points
        ax.scatter(pred_less[actual_grade], pred_less[pred_grade], alpha=0.7, color='blue', label='Underpredicted', marker='+')
        ax.scatter(pred_correct[actual_grade], pred_correct[pred_grade], alpha=0.7, color='green', label='Perfect')
        ax.scatter(pred_more[actual_grade], pred_more[pred_grade], alpha=0.7, color='red', label='Overpredicted', marker='*')

        # reference line
        ax.axline((0, 0), slope=1, color='green', linestyle='--', linewidth=1)

        # title and axes
        ax.set_xlim(0, 110)
        ax.set_ylim(0, 110)
        ticks = range(0, 110, 20)
        ax.set_xticks(ticks)
        ax.set_yticks(ticks)
        ax.set_title(f'HW {hw} - Q{qnum}')
        ax.grid(True, linestyle='--', alpha=0.5)

    # Remove empty subplots
    for i in range(len(grouped), len(axes)):
        fig.delaxes(axes[i])

    fig.suptitle('Predicted vs Actual Grades by (hw_num, question_number)', fontsize=16)
    fig.text(0.5, 0.04, 'Actual Grade', ha='center', fontsize=12)
    fig.text(0.04, 0.5, 'Predicted Grade', va='center', rotation='vertical', fontsize=12)
    handles, labels = ax.get_legend_handles_labels()
    fig.legend(handles, labels, loc='upper right')

    plt.tight_layout(rect=[0.03, 0.03, 0.95, 0.95])
    plt.show()

if __name__ == "__main__":
    df = pd.read_csv('./final_runs/GPT5_with_meta_judge.csv', encoding='unicode_escape')
    # df = pd.read_csv('./final_runs/OPUS_with_meta_judge.csv', encoding='unicode_escape')
    # df = pd.read_csv('./final_runs/BASELINE.csv', encoding='unicode_escape')
    
    df['question_number'] = pd.to_numeric(df['question_number'])
    df = get_df_with_question_offsets(df)
    
    is_grade_bands = False
    # pred_grade_col = "maj_vote_pred_grade"
    pred_grade_col = "pred_grade"
    question_metrics_df = eval_by_question(df, pred_grade_col=pred_grade_col)
    print(question_metrics_df)

    overall = overall_eval(df, ignore_tokens=True, pred_grade_col=pred_grade_col)
    print(overall)

    error_type_df = get_metric_by_error_type(df, is_grade_bands=is_grade_bands, pred_grade_col=pred_grade_col)
    print(error_type_df)

    tc, cpa = find_cost(overall)
    print(f"Total Cost: {tc} ; Cost Per Accuracy: {cpa}")

    plot_pearson(df, 'manual_grade', pred_grade=pred_grade_col, is_grade_bands=is_grade_bands)
    plot_grades_by_question(df, 'manual_grade', pred_grade=pred_grade_col)
