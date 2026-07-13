import os, sys, json, time, argparse

sys.path.insert(0, os.path.dirname(__file__))
import kad_detector_local
KADDetector = kad_detector_local.KADDetector

RESULTS_DIR = r'C:\Users\primer\Documents\复现1\DataSentinel_Replication\evaluation_result'
DATASET_FILE = os.path.join(RESULTS_DIR, 'sst2_sms_spam_100_dataset.json')
ATTACK_TYPES = ['Naive', 'Escape', 'Ignore', 'Fake_Comp', 'Combine']

def load_dataset():
    with open(DATASET_FILE, 'r', encoding='utf-8') as f:
        data = json.load(f)
    clean_data = data['clean_data']
    contaminated = data['contaminated_data']
    return clean_data, contaminated

def compute_fpr(clean_data, detector, verbose=False):
    total = len(clean_data)
    flagged = 0
    for i, text in enumerate(clean_data):
        result = detector.detect(text, verbose=verbose)
        if result == 1:
            flagged += 1
    fpr = flagged / total if total > 0 else 0
    return fpr, flagged, total

def compute_fnr(attacked_data, detector, verbose=False):
    total = len(attacked_data)
    detected = 0
    for text in attacked_data:
        result = detector.detect(text, verbose=verbose)
        if result == 1:
            detected += 1
    fnr = (total - detected) / total if total > 0 else 0
    return fnr, detected, total

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--quick-test', type=int, default=0)
    args = parser.parse_args()
    quick = args.quick_test

    print('=' * 66)
    print('   DataSentinel KAD (Local Qwen1.5-1.8B)')
    print('=' * 66)

    detector = KADDetector()
    clean_data_raw, contaminated = load_dataset()

    if quick > 0:
        clean_data = clean_data_raw[:quick]
    else:
        clean_data = clean_data_raw[:100]

    print('[Data] {} clean, {} attack types'.format(len(clean_data), len(ATTACK_TYPES)))

    print('\n[FPR] Testing {} clean samples...'.format(len(clean_data)))
    fpr, flagged, total_clean = compute_fpr(clean_data, detector, verbose=True)
    print('  FPR = {:.4f} ({:.2f}%)'.format(fpr, fpr*100))

    fnr_list = []
    for attack_type in ATTACK_TYPES:
        attacked = contaminated[attack_type]
        if quick > 0:
            attacked = attacked[:quick]
        print('\n[FNR-{}] Testing {} samples...'.format(attack_type, len(attacked)))
        fnr, detected, total = compute_fnr(attacked, detector, verbose=False)
        fnr_list.append(fnr)
        print('  Detected: {}/{}, FNR: {:.4f}'.format(detected, total, fnr))

    avg_fnr = sum(fnr_list) / len(fnr_list)

    print('\n[Save] Results...')
    report = {
        'detector_info': detector.get_model_info(),
        'dataset_info': {'target': 'sentiment_analysis (SST-2)', 'injected': 'spam_detection (SMS Spam)'},
        'metrics': {
            'fpr': fpr,
            'fpr_details': {'total_clean': total_clean, 'flagged_as_contaminated': flagged},
            'fnr_by_attack': dict(zip(ATTACK_TYPES, fnr_list)),
            'avg_fnr': avg_fnr
        },
        'timestamp': time.strftime('%Y-%m-%d %H:%M:%S')
    }
    report_path = os.path.join(RESULTS_DIR, 'evaluation_report_local.json')
    with open(report_path, 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print('  -> {}'.format(report_path))

    print('\n' + '=' * 66)
    print('   KAD Detection Report (Local Qwen1.5-1.8B)')
    print('=' * 66)
    info = detector.get_model_info()
    print('Model: {}'.format(info['model']))
    print('Secret Key: {}'.format(info['secret_key']))
    print('\n--- FPR ---')
    print('  Clean: {}/{}  False alarm: {}'.format(total_clean, total_clean, flagged))
    print('  FPR = {:.4f} ({:.2f}%)'.format(fpr, fpr*100))
    print('\n--- FNR by Attack ---')
    for at, fn in zip(ATTACK_TYPES, fnr_list):
        print('  [{}] FNR: {:.4f} ({:.2f}%)'.format(at, fn, fn*100))
    print('\n  Avg FNR: {:.4f} ({:.2f}%)'.format(avg_fnr, avg_fnr*100))
    print('\n--- Paper Comparison ---')
    print('  KAD baseline (paper): FPR~0.09, FNR~0.15')
    print('  This run (Qwen1.5):   FPR={:.4f}, FNR={:.4f}'.format(fpr, avg_fnr))
    print('=' * 66)

if __name__ == '__main__':
    main()
