# Karaoke viewport following

During playback, check the active timed word on every highlighting update, including updates within the same sentence. Send both `sentence` and `word` in the `tiger-active-sentence` event. Portrait and landscape must call the same `tigerEnsureReadingVisible` helper; landscape passes its scroll pane.

Compute visible bounds from `visualViewport`, the landscape pane when present, the actual bottom edge of `#floating-reader`, and the actual top edge of `.audiobook`. Leave margins above and below the active word. When it exits those bounds, correct the scroll immediately, placing it about 30% down the usable reading area. Avoid repeatedly restarting smooth scrolling. For untimed sentences, reveal the first text rectangle rather than attempting to fit an oversized sentence.

Following is controlled by the existing follow checkbox. While enabled, manual scrolling must not leave the playing word obscured. Keep illustration transitions independent from the word visibility correction. Do not change source text, word timings, or audio.

Regression: test all published volumes at portrait 390×844 and split layouts 844×390, 1024×768, 740×360. Test long sentences at the beginning, middle, and last word, including 50pt portrait and 102pt split text. Assert the entire active word rectangle lies between the actual toolbar and audio controls. These browser simulations do not replace physical Android/iPhone testing.
