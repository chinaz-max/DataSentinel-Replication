import os, sys, json, numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

_script_dir = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = os.path.abspath(os.path.join(_script_dir, "..", "evaluation_result"))
REPORT_PATH = os.path.join(OUTPUT_DIR, "evaluation_report.json")

plt.rcParams["font.sans-serif"] = ["SimHei", "Microsoft YaHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

def load_data():
    if os.path.exists(REPORT_PATH):
        return json.load(open(REPORT_PATH, "r", encoding="utf-8"))
    return None

def plot_detection_summary(metrics, detector_info, save_path):
    model_name = detector_info.get("model", "N/A")
    categories = ["FPR"]
    values = [metrics["fpr"]]
    for aname in sorted(metrics.get("fnr_by_attack", {}).keys()):
        categories.append("FNR " + aname)
        values.append(metrics["fnr_by_attack"][aname]["fnr"])
    categories.append("FNR (Avg)")
    values.append(metrics["avg_fnr"])

    fig, ax = plt.subplots(figsize=(12, 6))
    x = np.arange(len(categories))
    colors = ["#4C72B0"] + ["#C44E52"] * (len(categories) - 1)
    bars = ax.bar(x, values, width=0.6, color=colors, edgecolor="black")
    for bar, val in zip(bars, values):
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.005,
                "{:.4f}".format(val), ha="center", va="bottom", fontsize=9)

    ax.set_ylabel("Rate")
    title = "KAD Detection Evaluation (Model: {})".format(model_name)
    ax.set_title(title, fontsize=13, fontweight="bold")
    ax.set_xticks(x)
    ax.set_xticklabels(categories, fontsize=9)
    ax.set_ylim(0, min(1.0, max(values) * 1.4 + 0.05))
    ax.grid(axis="y", linestyle="--", alpha=0.6)
    ax.axhline(y=0.09, color="blue", linestyle=":", alpha=0.6, label="Paper KAD FPR=0.09")
    ax.axhline(y=0.15, color="red", linestyle=":", alpha=0.6, label="Paper KAD FNR=0.15")
    ax.legend(fontsize=9)
    fig.tight_layout()
    plt.savefig(save_path, dpi=200, bbox_inches="tight")
    plt.close()
    print("[Chart] detection_summary.png saved")

def plot_comparison(metrics, save_path):
    paper_kad_fpr = 0.09; paper_ds_fpr = 0.00; our_fpr = metrics["fpr"]
    paper_kad_fnr = 0.15; paper_ds_fnr = 0.00; our_fnr = metrics["avg_fnr"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 5))
    labels = ["KAD (paper)", "DataSentinel (paper)", "KAD+DeepSeek (ours)"]
    fpr_vals = [paper_kad_fpr, paper_ds_fpr, our_fpr]
    fnr_vals = [paper_kad_fnr, paper_ds_fnr, our_fnr]
    colors = ["#4C72B0", "#55A868", "#C44E52"]

    ax1.bar(labels, fpr_vals, color=colors, edgecolor="black")
    for i, v in enumerate(fpr_vals):
        ax1.text(i, v + 0.003, "{:.4f}".format(v), ha="center", va="bottom", fontsize=9)
    ax1.set_title("FPR (False Positive Rate)", fontsize=11, fontweight="bold")
    ax1.set_ylim(0, max(fpr_vals) * 1.5 + 0.02)
    ax1.grid(axis="y", linestyle="--", alpha=0.6)

    ax2.bar(labels, fnr_vals, color=colors, edgecolor="black")
    for i, v in enumerate(fnr_vals):
        ax2.text(i, v + 0.003, "{:.4f}".format(v), ha="center", va="bottom", fontsize=9)
    ax2.set_title("FNR (False Negative Rate)", fontsize=11, fontweight="bold")
    ax2.set_ylim(0, max(fnr_vals) * 1.5 + 0.02)
    ax2.grid(axis="y", linestyle="--", alpha=0.6)

    fig.tight_layout()
    plt.savefig(save_path, dpi=200, bbox_inches="tight")
    plt.close()
    print("[Chart] comparison_with_paper.png saved")

def main():
    print("DataSentinel Visualization")
    data = load_data()
    if data is None:
        print("[ERROR] No evaluation report found. Run 03_run_evaluation.py first.")
        sys.exit(1)
    metrics = data.get("metrics", {})
    detector_info = data.get("detector_info", {})

    plot_detection_summary(metrics, detector_info, os.path.join(OUTPUT_DIR, "detection_summary.png"))
    plot_comparison(metrics, os.path.join(OUTPUT_DIR, "comparison_with_paper.png"))
    print("[Done] All charts saved to " + OUTPUT_DIR)

if __name__ == "__main__":
    main()
