# Mapeia rostos (YuNet) e tremida da câmera em cada quadro do bruto -> analise.json
import cv2, numpy as np, json
cap = cv2.VideoCapture('../ref-zoom/bruto/IMG_0628.MOV')
DW, DH = 1080, 1920
det = cv2.FaceDetectorYN.create('../ref-zoom/yunet.onnx', '', (DW, DH), 0.6, 0.3, 50)
orb = cv2.ORB_create(2000); bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
prev = None; out = []
while True:
    ok, f = cap.read()
    if not ok: break
    t = cap.get(cv2.CAP_PROP_POS_MSEC) / 1000
    small = cv2.resize(f, (DW, DH), interpolation=cv2.INTER_AREA)
    _, faces = det.detect(small)
    fl = [] if faces is None else [[float(x[0] / DW), float(x[1] / DH), float(x[2] / DW), float(x[3] / DH), float(x[14])] for x in faces]
    g = cv2.cvtColor(cv2.resize(f, (540, 960), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
    dx = dy = 0.0; cut = False
    if prev is not None:
        k1, d1 = orb.detectAndCompute(prev, None); k2, d2 = orb.detectAndCompute(g, None)
        try:
            m = bf.match(d1, d2)
            p1 = np.float32([k1[x.queryIdx].pt for x in m]); p2 = np.float32([k2[x.trainIdx].pt for x in m])
            M, inl = cv2.estimateAffinePartial2D(p1, p2, method=cv2.RANSAC, ransacReprojThreshold=2)
            if M is None or inl.sum() < 30: cut = True
            else: dx, dy = float(M[0, 2] / 540), float(M[1, 2] / 960)
        except Exception: cut = True
    out.append({'t': t, 'faces': fl, 'dx': dx, 'dy': dy, 'cut': cut}); prev = g
json.dump(out, open('analise.json', 'w'))
print(len(out), 'quadros;', sum(1 for o in out if o['faces']), 'com rosto; cortes:', [round(o['t'], 2) for o in out if o['cut']])
