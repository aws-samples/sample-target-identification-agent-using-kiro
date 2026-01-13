import { atom } from 'jotai';
import { atomWithStorage } from 'jotai/utils';
import { Mode } from '@cloudscape-design/global-styles';

// Application Identity
export const appName = "Target Identification";

// Type Definitions
export type AuthedUserType = {
    userID: string;
    userName: string;
};

// Theme Management
export const themeAtom = atomWithStorage<Mode>('theme', Mode.Light);

export const toggleThemeAtom = atom(
    null,
    (get, set) => set(themeAtom, get(themeAtom) === Mode.Light ? Mode.Dark : Mode.Light)
);

// User Authentication
export const authedUserAtom = atom<AuthedUserType | null>(null);

// UI State - Info Drawer
export const infoDrawerAtom = atom(false);

export const openInfoDrawerAtom = atom(
    null,
    (_get, set) => set(infoDrawerAtom, true)
);

export const closeInfoDrawerAtom = atom(
    null,
    (_get, set) => set(infoDrawerAtom, false)
);

export const toggleInfoDrawerAtom = atom(
    null,
    (get, set) => set(infoDrawerAtom, !get(infoDrawerAtom))
);
