// Sab 6 fonts yahin load honge. Kisi bhi style se pehle ek baar chalana hai.
import {loadFont as loadTitle} from '@remotion/google-fonts/DMSerifDisplay';
import {loadFont as loadElegant} from '@remotion/google-fonts/CormorantGaramond';
import {loadFont as loadBody} from '@remotion/google-fonts/Inter';
import {loadFont as loadNumbers} from '@remotion/google-fonts/SpaceGrotesk';
import {loadFont as loadMono} from '@remotion/google-fonts/IBMPlexMono';
import {loadFont as loadDeva} from '@remotion/google-fonts/NotoSansDevanagari';

export const loadAllFonts = () => {
  loadTitle('normal', {weights: ['400'], subsets: ['latin']});
  loadElegant('normal', {weights: ['400', '500', '600'], subsets: ['latin']});
  loadElegant('italic', {weights: ['400', '500'], subsets: ['latin']});
  loadBody('normal', {weights: ['400', '500', '600'], subsets: ['latin']});
  loadNumbers('normal', {weights: ['400', '500', '700'], subsets: ['latin']});
  loadMono('normal', {weights: ['400', '500'], subsets: ['latin']});
  loadDeva('normal', {
    weights: ['400', '500', '700'],
    subsets: ['devanagari', 'latin'],
  });
};
