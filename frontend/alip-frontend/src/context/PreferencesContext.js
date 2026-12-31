import React, { createContext, useContext, useEffect, useState } from 'react';
import { MotionConfig, useReducedMotion } from 'framer-motion';

const PreferencesContext = createContext({ largeText: false, motion: true, still: false });

const read = (key) => {
  try { return localStorage.getItem(key); } catch { return null; }
};
const write = (key, value) => {
  try { localStorage.setItem(key, value); } catch { /* private window: the choice lasts until the page closes */ }
};

/** Text size and animations. They belong to this device, not to the account. */
export function PreferencesProvider({ children }) {
  const [largeText, setLargeText] = useState(() => read('alip_text') === 'large');
  const [motion, setMotion] = useState(() => read('alip_motion') !== 'off');
  const deviceWantsLess = useReducedMotion();

  useEffect(() => {
    document.documentElement.dataset.text = largeText ? 'large' : 'normal';
    write('alip_text', largeText ? 'large' : 'normal');
  }, [largeText]);

  useEffect(() => {
    document.documentElement.dataset.motion = motion ? 'on' : 'off';
    write('alip_motion', motion ? 'on' : 'off');
  }, [motion]);

  const still = !motion || Boolean(deviceWantsLess);
  return (
    <PreferencesContext.Provider value={{ largeText, setLargeText, motion, setMotion, still }}>
      <MotionConfig reducedMotion={still ? 'always' : 'never'}>{children}</MotionConfig>
    </PreferencesContext.Provider>
  );
}

export const usePreferences = () => useContext(PreferencesContext);
