import { Inject, Injectable } from '@nestjs/common';
import { CONSENT_TYPES, REQUIRED_CONSENTS } from '@worki/shared-types';
import type { ConsentDto, ConsentType } from '@worki/shared-types';
import type { GrantConsentInput } from '@worki/validation';
import { PrismaService } from '../../database/prisma.service';
import { AuditService } from '../audit/audit.service';
import type { AuthContext, ClientContext } from '../auth/auth.types';
import { PolicyService } from '../policy/policy.service';
import { consentRequired } from './account.errors';

/**
 * Consentimientos con historial: cada otorgamiento es una fila nueva y retirarlo solo marca
 * la fecha de revocación. El estado vigente de cada tipo es el de su fila más reciente.
 */
@Injectable()
export class ConsentsService {
  constructor(
    @Inject(PrismaService) private readonly prisma: PrismaService,
    @Inject(PolicyService) private readonly policy: PolicyService,
    @Inject(AuditService) private readonly audit: AuditService,
  ) {}

  async list(auth: AuthContext): Promise<ConsentDto[]> {
    return this.listForUser(this.policy.ownerId(auth));
  }

  async grant(
    auth: AuthContext,
    input: GrantConsentInput,
    ctx: ClientContext,
  ): Promise<ConsentDto> {
    const userId = this.policy.ownerId(auth);

    const latest = await this.prisma.consent.findFirst({
      where: { userId, type: input.type },
      orderBy: { grantedAt: 'desc' },
    });

    // Idempotente: si ya está otorgado con esta misma versión, no se duplica.
    const alreadyGranted = latest !== null && latest.revokedAt === null && latest.version === input.version;
    if (!alreadyGranted) {
      await this.prisma.consent.create({
        data: { userId, type: input.type, version: input.version },
      });
      await this.audit.record({
        action: 'privacy.consent_granted',
        userId,
        ip: ctx.ip,
        userAgent: ctx.userAgent,
        metadata: { type: input.type, version: input.version },
      });
    }
    return this.stateOf(userId, input.type);
  }

  async revoke(auth: AuthContext, type: ConsentType, ctx: ClientContext): Promise<ConsentDto> {
    const userId = this.policy.ownerId(auth);
    if (REQUIRED_CONSENTS.includes(type)) throw consentRequired();

    const result = await this.prisma.consent.updateMany({
      where: { userId, type, revokedAt: null },
      data: { revokedAt: new Date() },
    });
    if (result.count > 0) {
      await this.audit.record({
        action: 'privacy.consent_revoked',
        userId,
        ip: ctx.ip,
        userAgent: ctx.userAgent,
        metadata: { type },
      });
    }
    return this.stateOf(userId, type);
  }

  private async stateOf(userId: string, type: ConsentType): Promise<ConsentDto> {
    const all = await this.listForUser(userId);
    const found = all.find((consent) => consent.type === type);
    if (!found) throw new Error(`Tipo de consentimiento desconocido: ${type}`);
    return found;
  }

  private async listForUser(userId: string): Promise<ConsentDto[]> {
    const rows = await this.prisma.consent.findMany({
      where: { userId },
      orderBy: { grantedAt: 'desc' },
    });

    return CONSENT_TYPES.map((type) => {
      const latest = rows.find((row) => row.type === type);
      return {
        type,
        required: REQUIRED_CONSENTS.includes(type),
        granted: latest !== undefined && latest.revokedAt === null,
        version: latest?.version ?? null,
        grantedAt: latest?.grantedAt.toISOString() ?? null,
        revokedAt: latest?.revokedAt?.toISOString() ?? null,
      };
    });
  }
}
