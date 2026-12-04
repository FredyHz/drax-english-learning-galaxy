import { Injectable } from '@nestjs/common';
import type { AppMode } from '@worki/shared-types';
import { AppException } from '../../common/exceptions/app.exception';
import type { AuthContext } from '../auth/auth.types';

/**
 * Reglas de acceso centralizadas. En V0.1 la regla es: "cada persona accede solo a lo suyo".
 * Más adelante se añadirán aquí los roles y membresías de WORKI Profesional.
 *
 * Ningún endpoint de cuenta recibe un identificador de usuario: siempre se opera sobre el
 * dueño de la sesión (/me), de modo que es imposible pedir datos de otra persona.
 */
@Injectable()
export class PolicyService {
  /** Dueño de los datos para una petición autenticada. */
  ownerId(auth: AuthContext): string {
    return auth.userId;
  }

  /** Falla con 404 (sin revelar que existe) si un recurso pertenece a otra persona. */
  assertOwner(auth: AuthContext, resourceOwnerId: string): void {
    if (resourceOwnerId !== auth.userId) {
      throw new AppException(404, 'NOT_FOUND', 'No se encontró el recurso solicitado');
    }
  }

  isModeEnabled(enabledModes: readonly AppMode[], mode: AppMode): boolean {
    return enabledModes.includes(mode);
  }
}
