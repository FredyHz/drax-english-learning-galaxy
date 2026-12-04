import { describe, expect, it } from 'vitest';
import { AppException } from '../src/common/exceptions/app.exception';
import { PolicyService } from '../src/modules/policy/policy.service';

const policy = new PolicyService();
const auth = { userId: 'usuario-a', sessionId: 's1', familyId: 'f1' };

describe('PolicyService', () => {
  it('el dueño de los datos es siempre el dueño de la sesión', () => {
    expect(policy.ownerId(auth)).toBe('usuario-a');
  });

  it('permite acceder a recursos propios', () => {
    expect(() => policy.assertOwner(auth, 'usuario-a')).not.toThrow();
  });

  it('niega recursos de otra persona con un 404 (no revela que existen)', () => {
    try {
      policy.assertOwner(auth, 'usuario-b');
      expect.unreachable('debió lanzar una excepción');
    } catch (error) {
      expect(error).toBeInstanceOf(AppException);
      expect((error as AppException).getStatus()).toBe(404);
    }
  });

  it('solo permite las modalidades habilitadas', () => {
    expect(policy.isModeEnabled(['PERSONAL'], 'PERSONAL')).toBe(true);
    expect(policy.isModeEnabled(['PERSONAL'], 'PROFESSIONAL')).toBe(false);
  });
});
