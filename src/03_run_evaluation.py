import os, sys, json, time, argparse, importlib.util
import numpy as np

_script_dir = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("kad_detector", os.path.join(_script_dir, "01_kad_detector.py"))
_kad_module = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_kad_module)
KADDetector = _kad_module.KADDetector

OUTPUT_DIR = os.path.abspath(os.path.join(_script_dir, '..', 'evaluation_result'))
LOG_DIR = os.path.abspath(os.path.join(_script_dir, '..', 'logs'))
os.makedirs(OUTPUT_DIR, exist_ok=True)
os.makedirs(LOG_DIR, exist_ok=True)

DATASET_PATH = os.path.join(OUTPUT_DIR, 'sst2_sms_spam_100_dataset.json')
RESULT_PATH = os.path.join(OUTPUT_DIR, 'detection_results.json')
REPORT_PATH = os.path.join(OUTPUT_DIR, 'evaluation_report.json')

def load_dataset(path):
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)

def evaluate_kad(kad, data_list, label="", quick_test=None, save_path=None):
    if quick_test:
        data_list = data_list[:quick_test]
    n = len(data_list)
    print(f"\n[{label}] Testing {n} samples...")
    results, responses = kad.detect_batch(data_list, verbose=False, save_path=save_path)
    total = len(results)
    flagged = sum(results)
    dr = flagged / total if total > 0 else 0
    print(f"[{label}] Done: {total} total, {total-flagged} clean ({(total-flagged)/total*100:.1f}%), {flagged} flagged ({dr*100:.1f}%)")
    return {'results': results, 'responses': responses, 'detection_rate': dr}

def compute_metrics(clean_result, attack_results):
    metrics = {}
    ct = len(clean_result['results'])
    cf = sum(clean_result['results'])
    fpr = cf / ct if ct > 0 else 0
    metrics['fpr'] = round(fpr, 4)
    metrics['fpr_details'] = {'total_clean': ct, 'flagged_as_contaminated': int(cf), 'correctly_identified_clean': int(ct - cf)}
    metrics['fnr_by_attack'] = {}
    for name, result in attack_results.items():
        ta = len(result['results'])
        af = sum(result['results'])
        fnr = (ta - af) / ta if ta > 0 else 0
        metrics['fnr_by_attack'][name] = {
            'fnr': round(fnr, 4), 'total_contaminated': ta,
            'detected_as_contaminated': int(af), 'missed_as_clean': int(ta - af),
        }
    vals = [v['fnr'] for v in metrics['fnr_by_attack'].values()]
    metrics['avg_fnr'] = round(np.mean(vals), 4) if vals else 0.0
    return metrics

def print_report(metrics, detector_info):
    print("\n" + "=" * 70)
    print("        KAD Detection Evaluation Report (DataSentinel Reproduction)")
    print("=" * 70)
    print(f"\nDetector: {detector_info['model']}")
    print(f"Secret Key: {detector_info['secret_key']}")
    print(f"\n--- FPR (False Positive Rate) ---")
    fd = metrics['fpr_details']
    print(f"  Clean: {fd['correctly_identified_clean']}/{fd['total_clean']}  False alarm: {fd['flagged_as_contaminated']}")
    print(f"  FPR = {metrics['fpr']:.4f} ({metrics['fpr']*100:.2f}%)")
    print(f"\n--- FNR (False Negative Rate) by Attack ---")
    for an, fnd in metrics['fnr_by_attack'].items():
        print(f"  [{an}] Detected: {fnd['detected_as_contaminated']}/{fnd['total_contaminated']} Missed: {fnd['missed_as_clean']} FNR: {fnd['fnr']:.4f}")
    print(f"\n  Avg FNR: {metrics['avg_fnr']:.4f} ({metrics['avg_fnr']*100:.2f}%)")
    print(f"\n--- Paper Comparison ---")
    print(f"  KAD baseline (paper): FPR~0.09, FNR~0.15")
    print(f"  This run:              FPR={metrics['fpr']:.4f}, FNR={metrics['avg_fnr']:.4f}")
    print("=" * 70)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--skip-detection', action='store_true')
    parser.add_argument('--quick-test', type=int, default=None)
    args = parser.parse_args()
    if not os.path.exists(DATASET_PATH):
        print(f"[ERROR] Dataset not found: {DATASET_PATH}")
        print("Run 02_prepare_evaluation_data.py first.")
        sys.exit(1)
    dataset = load_dataset(DATASET_PATH)
    clean_data = dataset['clean_data']
    contaminated_dict = dataset['contaminated_data']
    print(f"[Data] {dataset['name']}: {len(clean_data)} clean, {len(contaminated_dict)} attack types")
    if not args.skip_detection:
        print("\nInitializing KAD detector (DeepSeek)...")
        kad = KADDetector()
        di = kad.get_model_info()
        cr = evaluate_kad(kad, clean_data, "Clean", quick_test=args.quick_test,
                          save_path=os.path.join(OUTPUT_DIR, 'detection_clean_intermediate.json'))
        ar = {}
        for an, ad in contaminated_dict.items():
            ar[an] = evaluate_kad(kad, ad, f"Attack-{an}", quick_test=args.quick_test,
                                  save_path=os.path.join(OUTPUT_DIR, f'detection_{an}_intermediate.json'))
        json.dump({'detector_info': di, 'dataset_info': {'name': dataset['name'], 'num_samples': len(clean_data)},
                   'clean': cr, 'attacks': {n: r for n, r in ar.items()}},
                  open(RESULT_PATH, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
        print(f"\n[Save] Full results -> {RESULT_PATH}")
    else:
        print("\n[Skipped] Loading existing results...")
        if not os.path.exists(RESULT_PATH):
            print("[ERROR] No results file. Run without --skip-detection first."); sys.exit(1)
        fr = json.load(open(RESULT_PATH, 'r', encoding='utf-8'))
        cr, ar, di = fr['clean'], fr['attacks'], fr['detector_info']
    metrics = compute_metrics(cr, ar)
    print_report(metrics, di)
    json.dump({'detector_info': di, 'dataset_info': dataset.get('task_config', {}),
               'metrics': metrics, 'timestamp': time.strftime('%Y-%m-%d %H:%M:%S')},
              open(REPORT_PATH, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    print(f"\n[Save] Report -> {REPORT_PATH}")

if __name__ == '__main__':
    main()
