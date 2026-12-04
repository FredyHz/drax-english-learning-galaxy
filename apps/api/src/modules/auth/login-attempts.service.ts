import { Inject, Injectable } from '@nestjs/common';
import { PrismaService } from '../../database/prisma.service';
import { AuditService } from '../audit/audit.service';
import { accountLocked } from './auth.errors';
import type { ClientContext } from './auth.types';
import { lockoutMinutes } from './lockout';

/**
 * Bloqueo progresivo por intentos fallidos. Lo comparten el inicio de sesión y las acciones que
 * piden la contraseña (eliminar cuenta, cambiar contraseña), para que nadie con una sesión robada
 * pueda adivinar la contraseña sin que cuente.
 */
@Injectable()
export class LoginAttemptsService {
  constructor(
    @Inject(PrismaService) private readonly prisma: PrismaService,
    @Inject(AuditService) private readonly audit: AuditService,
  ) {}

  /** Lanza 429 si la cuenta está bloqueada en este momento. */
  async assertNotLocked(
    user: { id: string; lockedUntil: Date | null },
    ctx: ClientContext,
  ): Promise<void> {
    const now = new Date();
    if (user.lockedUntil && user.lockedUntil > now) {
      await this.audit.record({
        action: 'auth.login_blocked',
        userId: user.id,
        ip: ctx.ip,
        userAgent: ctx.userAgent,
      });
      throw accountLocked(Math.ceil((user.lockedUntil.getTime() - now.getTime()) / 1000));
    }
  }

  /** Suma un fallo y bloquea la cuenta cuando corresponde. */
  async registerFailure(userId: string, ctx: ClientContext): Promise<void> {
    const updated = await this.prisma.user.update({
      where: { id: userId },
      data: { failedLoginCount: { increment: 1 } },
      select: { failedLoginCount: true },
    });

    const minutes = lockoutMinutes(updated.failedLoginCount);
    if (minutes !== null) {
      await this.prisma.user.update({
        where: { id: userId },
        data: { lockedUntil: new Date(Date.now() + minutes * 60_000) },
      });
      await this.audit.record({
        action: 'auth.account_locked',
        userId,
        ip: ctx.ip,
        userAgent: ctx.userAgent,
        metadata: { minutes },
      });
    }

    await this.audit.record({
      action: 'auth.login_failed',
      userId,
      ip: ctx.ip,
      userAgent: ctx.userAgent,
    });
  }
}
