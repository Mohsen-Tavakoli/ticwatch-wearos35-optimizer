package io.github.fitshortcut;

import android.accessibilityservice.AccessibilityService;
import android.content.ComponentName;
import android.content.Intent;
import android.os.Handler;
import android.os.Looper;
import android.view.KeyEvent;
import android.view.accessibility.AccessibilityEvent;

public class ButtonKeyService extends AccessibilityService {
    private final Handler handler = new Handler(Looper.getMainLooper());
    private boolean longPressTriggered = false;
    private final Runnable longPressRunnable = new Runnable() {
        @Override
        public void run() {
            longPressTriggered = true;
            launchFitWorkout();
        }
    };

    private void launchFitWorkout() {
        try {
            Intent i = new Intent(Intent.ACTION_MAIN);
            i.setComponent(new ComponentName(
                "com.google.android.apps.fitness",
                "com.google.android.wearable.fitness.realtime.RealtimeLauncherActivity"
            ));
            i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TOP);
            startActivity(i);
        } catch (Exception e) {
        }
    }

    @Override
    protected boolean onKeyEvent(KeyEvent event) {
        int code = event.getKeyCode();
        // 264 = KEYCODE_STEM_PRIMARY (Bottom Right Button on Wear OS 3.5), 265 = KEYCODE_STEM_1
        if (code == 264 || code == 265) {
            if (event.getAction() == KeyEvent.ACTION_DOWN) {
                if (event.getRepeatCount() == 0) {
                    longPressTriggered = false;
                    handler.postDelayed(longPressRunnable, 400);
                }
                return false;
            } else if (event.getAction() == KeyEvent.ACTION_UP) {
                handler.removeCallbacks(longPressRunnable);
                if (longPressTriggered) {
                    longPressTriggered = false;
                    return true;
                }
            }
        }
        return false;
    }

    @Override
    public void onAccessibilityEvent(AccessibilityEvent event) {}

    @Override
    public void onInterrupt() {}
}
