import { AppException } from '../../common/exceptions/app.exception';

/**
 * 403 y no 401: el usuario SÍ tiene sesión; un 401 haría que el cliente intente renovar
 * la sesión en bucle.
 */
export const passwordIncorrect = () =>
  new AppException(403, 'PASSWORD_INCORRECT', 'La contraseña no es correcta');

export const modeNotAvailable = () =>
  new AppException(
    403,
    'MODE_NOT_AVAILABLE',
    'Esta modalidad todavía no está disponible para tu cuenta',
  );

export const consentRequired = () =>
  new AppException(
    409,
    'CONSENT_REQUIRED',
    'Este consentimiento es necesario para usar WORKI. Si quieres retirarlo, elimina tu cuenta',
  );
