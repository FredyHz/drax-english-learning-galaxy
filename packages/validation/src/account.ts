import { z } from 'zod';
import { APP_MODES, CONSENT_TYPES } from '@worki/shared-types';

/** Cambio de modalidad activa (PUT /me/mode). */
export const setModeSchema = z.strictObject({
  mode: z.enum(APP_MODES, { error: 'Modalidad no válida' }),
});
export type SetModeInput = z.infer<typeof setModeSchema>;

/** Tipo de consentimiento usado como parámetro de ruta. */
export const consentTypeSchema = z.enum(CONSENT_TYPES, {
  error: 'Tipo de consentimiento no válido',
});
