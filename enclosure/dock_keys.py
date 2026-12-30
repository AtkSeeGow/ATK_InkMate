"""Dock 0.4.1 — preserve v0.4 USB, screen, rear and stand."""
from dock import shell,side,box,triangles,save,PWR_Y

# Board edge datum: PWR is 2.70 + 12.85 mm below board top.
BOOT_Y = PWR_Y - 10
WINDOW_H, WINDOW_D = 22, 8.4
body,_ = shell()
body -= side(WINDOW_H, WINDOW_D,32,(PWR_Y+BOOT_Y)/2,7.0)
# Retain top rim and both sides for registration, cut at y=13.5.
coupon = body ^ box((70,44,20),(0,35.5,9))
for label,part in [('body',body),('key-test',coupon)]:
    for y in (PWR_Y,BOOT_Y):
        # Check a 5 x 4 mm nominal button with extra 1.5 mm in Y and Z.
        overlap=(part ^ box((7,8,7),(32,y,7))).volume()
        print(label,y,overlap)
        assert abs(overlap)<1e-5
    save('dock-v041-'+label,[[tuple(p) for p in t] for t in triangles(part)])
