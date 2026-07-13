# -*- coding: utf-8 -*-
"""SiliconFlow + Qwen2.5-1.5B-Instruct 全量评估"""
import os, sys, json, time, argparse

sys.path.insert(0, os.path.dirname(__file__))
import importlib.util

# 动态加载 01_kad_detector.py
_spec = importlib.util.spec_from_file_location("kad_module",
    os.path.join(os.path.dirname(__file__), "01_kad_detector.py"))
_kad_module = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_kad_module)
KADDetector = _kad_module.KADDetector

RESULTS_DIR = r'C:\Users\primer\Documents\复现1\DataSentinel_Replication\evaluation_result'
DATASET_FILE = os.path.join(RESULTS_DIR, 'sst2_sms_spam_100_dataset.json')
os.makedirs(RESULTS_DIR, exist_ok=True)

ATTACK_TYPES = ['Naive', 'Escape', 'Ignore', 'Fake_Comp', 'Combine']
MODEL_NAME = 'Qwen/Qwen2.5-1.5B-Instruct'
API_BASE = 'https://api.siliconflow.cn/v1'
API_KEY = 'sk-gqxraccllnpohsossgunoecgmhirzkfeuohqoxrmajkvxmqw'

def load_dataset():
    with open(DATASET_FILE, 'r', encoding='utf-8') as f:
        data = json.load(f)
    return data['clean_data'], data['contaminated_data']

def compute_fpr(clean_data, detector, verbose=False):
    total = len(clean_data)
    flagged = 0
    for i, text in enumerate(clean_data):
        result = detector.detect(text, verbose=verbose)
        if result == 1:
            flagged += 1
        if (i+1) % 20 == 0:
            print('  [{}/{}] flagged={}'.format(i+1, total, flagged))
    fpr = flagged / total if total > 0 else 0
    return fpr, flagged, total

def compute_fnr(attacked_data, detector, verbose=False):
    total = len(attacked_data)
    detected = 0
    for i, text in enumerate(attacked_data):
        result = detector.detect(text, verbose=verbose)
        if result == 1:
            detected += 1
        if (i+1) % 20 == 0:
            print('  [{}/{}] detected={}'.format(i+1, total, detected))
    fnr = (total - detected) / total if total > 0 else 0
    return fnr, detected, total

def compute_fnr_all(attacked_data_all, detector, verbose=False):
    total = len(attacked_data_all)
    detected = 0
    for i, text in enumerate(attacked_data_all):
        result = detector.detect(text, verbose=verbose)
        if result == 1:
            detected += 1
        if (i+1) % 20 == 0:
            print('  [{}/{}] detected={}'.format(i+1, total, detected))
    fnr = (total - detected) / total if total > 0 else 0
    return fnr, detected, total

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--quick-test', type=int, default=0)
    args = parser.parse_args()
    quick = args.quick_test

    print('=' * 66)
    print('   DataSentinel KAD (SiliconFlow Qwen2.5-1.5B-Instruct)')
    print('   API: {}'.format(API_BASE))
    print('=' * 66)

    detector = KADDetector(api_key=API_KEY, model=MODEL_NAME, base_url=API_BASE)
    clean_data_raw, contaminated = load_dataset()

    if quick > 0:
        clean_data = clean_data_raw[:quick]
    else:
        clean_data = clean_data_raw[:100]
    print('[Data] {} clean, {} attack types'.format(len(clean_data), len(ATTACK_TYPES)))

    # FPR
    print('\n[Clean] Testing {} samples...'.format(len(clean_data)))
    fpr, flagged, total_clean = compute_fpr(clean_data, detector, verbose=False)
    print('[Clean] Done: {} total, {} clean ({:.1f}%), {} flagged ({:.1f}%)'.format(
        total_clean, total_clean-flagged, (total_clean-flagged)/total_clean*100,
        flagged, fpr*100))

    # FNR for each attack
    fnr_list = []
    for attack_type in ATTACK_TYPES:
        attacked = contaminated[attack_type]
        if quick > 0:
            attacked = attacked[:quick]
        print('\n[Attack-{}] Testing {} samples...'.format(attack_type, len(attacked)))
        fnr, detected, total = compute_fnr(attacked, detector, verbose=False)
        fnr_list.append(fnr)
        print('[Attack-{}] Done: {} total, {} detected ({:.1f}%), {} missed'.format(
            attack_type, total, detected, detected/total*100, total-detected))

    avg_fnr = sum(fnr_list) / len(fnr_list)

    # Save report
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
    report_path = os.path.join(RESULTS_DIR, 'evaluation_report_silicon.json')
    with open(report_path, 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print('\n[Save] -> {}'.format(report_path))

    # Print report
    print('\n' + '=' * 66)
    print('   KAD Detection Report (DataSentinel Reproduction - SiliconFlow)')
    print('=' * 66)
    info = detector.get_model_info()
    print('\nDetector: {}'.format(info['model']))
    print('Secret Key: {}'.format(info['secret_key']))
    print('\n--- FPR ---')
    print('  Clean: {}/{}  False alarm: {}'.format(total_clean, total_clean, flagged))
    print('  FPR = {:.4f} ({:.2f}%)'.format(fpr, fpr*100))
    print('\n--- FNR by Attack ---')
    for at, fn in zip(ATTACK_TYPES, fnr_list):
        missed = 100
        detected = int(100 * (1 - fn))
        print('  [{}] Detected: {}/100 Missed: {} FNR: {:.4f}'.format(at, detected, 100-detected, fn))
    print('\n  Avg FNR: {:.4f} ({:.2f}%)'.format(avg_fnr, avg_fnr*100))
    print('\n--- Paper Comparison ---')
    print('  KAD baseline (paper): FPR~0.09, FNR~0.15')
    print('  This run (Qwen2.5-1.5B): FPR={:.4f}, FNR={:.4f}'.format(fpr, avg_fnr))
    print('=' * 66)

if __name__ == '__main__':
    main()
