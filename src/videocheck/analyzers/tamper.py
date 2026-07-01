"""
VideoCheck Pro - 局部篡改分析模块
"""
import numpy as np
import cv2
from pathlib import Path
from .base import Analyzer, AnalysisResult, RiskLevel

class TamperAnalyzer(Analyzer):
    """检测局部篡改：Copy-Move、克隆区域、物体移除/插入等"""

    @property
    def name(self) -> str:
        return "局部篡改分析"

    def analyze(self) -> AnalysisResult:
        result = self.result
        result.weight = 0.10
        cap = cv2.VideoCapture(self.video_path_str)
        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        sample_step = max(1, total // 50) if total > 50 else 1
        suspicious_regions = []
        orb = cv2.ORB_create(nfeatures=500)
        checked = 0

        for i in range(0, total, sample_step):
            cap.set(cv2.CAP_PROP_POS_FRAMES, i)
            ret, frame = cap.read()
            if not ret:
                continue
            checked += 1
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            gray = cv2.resize(gray, (320, 180))

        # 使用 ORB 特征匹配检测 Copy-Move
            kp, des = orb.detectAndCompute(gray, None)
            if des is not None and len(kp) > 10:
                bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=False)
                matches = bf.knnMatch(des, des, k=2)
                good_matches = []
                for match_pair in matches:
                    if len(match_pair) == 2:
                        m, n = match_pair
                        if m.distance < 0.75 * n.distance and m.queryIdx != m.trainIdx:
                            good_matches.append(m)

                if len(good_matches) > 20:
                    src_pts = np.float32([kp[m.queryIdx].pt for m in good_matches])
                    dst_pts = np.float32([kp[m.trainIdx].pt for m in good_matches])
                    try:
                        _, mask = cv2.findHomography(src_pts, dst_pts, cv2.RANSAC, 5.0)
                        if mask is not None:
                            inliers = int(np.sum(mask))
                            if inliers > len(good_matches) * 0.6 and inliers > 10:
                                suspicious_regions.append({
                                    "frame": i,
                                    "matches": len(good_matches),
                                    "inliers": inliers,
                                    "inlier_ratio": round(float(inliers / len(good_matches)), 3),
                                    "region_type": "copy-move",
                                })
                    except cv2.error:
                        pass

        cap.release()

        # 生成篡改标记图
        heatmap_path = None
        if suspicious_regions:
            import matplotlib
            matplotlib.use("Agg")
            import matplotlib.pyplot as plt
            fig, ax = plt.subplots(figsize=(10, 4))
            inliers = [r["inliers"] for r in suspicious_regions]
            ax.bar(range(len(suspicious_regions)), inliers, color="coral", alpha=0.7)
            ax.set_xlabel("异常序号")
            ax.set_ylabel("内点数")
            ax.set_title("可疑篡改区域检测结果")
            ax.grid(True, alpha=0.3)
            plt.tight_layout()
            heatmap_path = str(self.output_dir / "heatmap" / "tamper_detection.png")
            plt.savefig(heatmap_path, dpi=150, bbox_inches="tight")
            plt.close()

        result.details = {
            "frames_analyzed": checked,
            "suspicious_count": len(suspicious_regions),
            "suspicious_regions": suspicious_regions[:20],
            "method": "ORB + RANSAC",
            "descriptor": "ORB",
        }

        score = 100.0
        if len(suspicious_regions) > 0:
            score -= len(suspicious_regions) * 10
            self._add_anomaly(f"检测到 {len(suspicious_regions)} 处疑似 Copy-Move 篡改", "critical")
        result.score = max(score, 0)
        result.risk_level = self._calculate_risk_level(result.score)
        result.risk_score = 100 - result.score
        result.evidence.append(self._evidence(
            f"局部篡改分析完成，可疑区域: {len(suspicious_regions)} 处",
            {"suspicious_count": len(suspicious_regions)},
            viz_path=heatmap_path
        ))
        return result
