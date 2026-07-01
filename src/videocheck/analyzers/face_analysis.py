"""
VideoCheck Pro - 人脸一致性分析模块
"""
import numpy as np
import cv2
from pathlib import Path
from .base import Analyzer, AnalysisResult, RiskLevel

class FaceAnalysisAnalyzer(Analyzer):
    """分析视频中人脸的一致性，检测 DeepFake 痕迹"""

    @property
    def name(self) -> str:
        return "人脸一致性分析"

    def analyze(self) -> AnalysisResult:
        result = self.result
        result.weight = 0.10
        cap = cv2.VideoCapture(self.video_path_str)
        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        sample_step = max(1, total // 100) if total > 100 else 1

        face_cascade = cv2.CascadeClassifier(
        cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        )
        face_count = 0
        checked = 0
        face_quality_scores = []
        eye_visible_counts = []
        mouth_aspect_ratios = []

        for i in range(0, total, sample_step):
            cap.set(cv2.CAP_PROP_POS_FRAMES, i)
            ret, frame = cap.read()
            if not ret:
                continue
            checked += 1
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = face_cascade.detectMultiScale(gray, 1.1, 5, minSize=(60, 60))
            if len(faces) > 0:
                face_count += 1
                for (x, y, w, h) in faces:
                    face_roi = gray[y:y+h, x:x+w]
                    if face_roi.size > 0:
                        lap_var = cv2.Laplacian(face_roi, cv2.CV_64F).var()
                        face_quality_scores.append(lap_var)
                # 眼部区域
                    eye_roi = gray[y:y+h//3, x:x+w]
                    if eye_roi.size > 0:
                        eye_edges = cv2.Canny(eye_roi, 30, 100)
                        eye_visible_counts.append(np.sum(eye_edges > 0) / eye_roi.size)
                # 嘴部区域
                    mouth_y = y + 2*h//3
                    mouth_roi = gray[mouth_y:mouth_y+h//3, x:x+w]
                    if mouth_roi.size > 0:
                        mouth_edges = cv2.Canny(mouth_roi, 30, 100)
                        mouth_aspect_ratios.append(
                            np.sum(mouth_edges > 0) / mouth_roi.size
                        )

        cap.release()

        face_quality_avg = float(np.mean(face_quality_scores)) if face_quality_scores else 0
        eye_avg = float(np.mean(eye_visible_counts)) if eye_visible_counts else 0
        mouth_avg = float(np.mean(mouth_aspect_ratios)) if mouth_aspect_ratios else 0

        face_anomalies = []
        if face_count > 0:
            if face_quality_avg < 5:
                face_anomalies.append("人脸区域模糊度过低，可能存在 AI 生成")
            if eye_avg < 0.01:
                face_anomalies.append("眼部细节过少，可能存在面部合成")
            if mouth_avg < 0.01:
                face_anomalies.append("嘴部细节过少，可能存在面部合成")
        else:
            face_anomalies.append("未检测到人脸（可能不含人脸或质量过低）")

        result.details = {
            "frames_analyzed": checked,
            "faces_detected": face_count,
            "face_ratio": round(face_count / checked, 4) if checked > 0 else 0,
            "face_quality_avg": round(face_quality_avg, 4),
            "eye_detail_score": round(eye_avg, 6),
            "mouth_detail_score": round(mouth_avg, 6),
            "anomalies": face_anomalies,
            "haar_cascade_used": "haarcascade_frontalface_default.xml",
        }

        score = 100.0
        if face_anomalies:
            deduction = min(len(face_anomalies) * 15, 50)
            score -= deduction
            for a in face_anomalies:
                self._add_anomaly(a, "high")

        result.score = max(score, 0)
        result.risk_level = self._calculate_risk_level(result.score)
        result.risk_score = 100 - result.score
        result.evidence.append(self._evidence(
            f"人脸分析完成，检测到 {face_count} 帧含人脸",
            result.details
        ))
        return result
