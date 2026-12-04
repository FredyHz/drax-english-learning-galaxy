import {
  Body,
  Controller,
  Delete,
  Get,
  HttpCode,
  Inject,
  Param,
  Patch,
  Post,
  Put,
  Req,
  Res,
} from '@nestjs/common';
import { ApiTags } from '@nestjs/swagger';
import { Throttle } from '@nestjs/throttler';
import type { ConsentDto, ConsentType, MeResponse, ProfessionalInterestDto } from '@worki/shared-types';
import {
  changePasswordSchema,
  consentTypeSchema,
  deleteAccountSchema,
  grantConsentSchema,
  onboardingSchema,
  professionalInterestSchema,
  profileUpdateSchema,
  setModeSchema,
} from '@worki/validation';
import type {
  ChangePasswordInput,
  DeleteAccountInput,
  GrantConsentInput,
  OnboardingInput,
  ProfessionalInterestInput,
  ProfileUpdateInput,
  SetModeInput,
} from '@worki/validation';
import type { Request, Response } from 'express';
import { ZodValidationPipe } from '../../common/pipes/zod-validation.pipe';
import { AuthCookies } from '../auth/auth-cookies';
import type { AuthContext } from '../auth/auth.types';
import { getClientContext } from '../auth/client-context';
import { CurrentUser } from '../auth/decorators/current-user.decorator';
import { AccountSecurityService } from './account-security.service';
import { ConsentsService } from './consents.service';
import { PrivacyService } from './privacy.service';
import { ProfileService } from './profile.service';

/**
 * Todo lo de la cuenta cuelga de /me: ningún endpoint recibe un identificador de usuario,
 * así que cada persona solo puede operar sobre sus propios datos.
 * Todas las rutas exigen sesión (guard global).
 */
@ApiTags('me')
@Controller('me')
export class MeController {
  constructor(
    @Inject(ProfileService) private readonly profile: ProfileService,
    @Inject(ConsentsService) private readonly consents: ConsentsService,
    @Inject(PrivacyService) private readonly privacy: PrivacyService,
    @Inject(AccountSecurityService) private readonly security: AccountSecurityService,
    @Inject(AuthCookies) private readonly cookies: AuthCookies,
  ) {}

  // ------------------------------------------------------------------ perfil

  @Get()
  getMe(@CurrentUser() auth: AuthContext): Promise<MeResponse> {
    return this.profile.getMe(auth);
  }

  @Patch()
  updateProfile(
    @Body(new ZodValidationPipe(profileUpdateSchema)) body: ProfileUpdateInput,
    @CurrentUser() auth: AuthContext,
    @Req() req: Request,
  ): Promise<MeResponse> {
    return this.profile.updateProfile(auth, body, getClientContext(req));
  }

  @Post('onboarding')
  @HttpCode(200)
  completeOnboarding(
    @Body(new ZodValidationPipe(onboardingSchema)) body: OnboardingInput,
    @CurrentUser() auth: AuthContext,
    @Req() req: Request,
  ): Promise<MeResponse> {
    return this.profile.completeOnboarding(auth, body, getClientContext(req));
  }

  @Put('mode')
  setMode(
    @Body(new ZodValidationPipe(setModeSchema)) body: SetModeInput,
    @CurrentUser() auth: AuthContext,
    @Req() req: Request,
  ): Promise<MeResponse> {
    return this.profile.setMode(auth, body.mode, getClientContext(req));
  }

  // ----------------------------------------------- interés en WORKI Profesional

  @Get('professional-interest')
  getProfessionalInterest(@CurrentUser() auth: AuthContext): Promise<ProfessionalInterestDto> {
    return this.profile.getProfessionalInterest(auth);
  }

  @Post('professional-interest')
  @HttpCode(200)
  registerProfessionalInterest(
    @Body(new ZodValidationPipe(professionalInterestSchema)) body: ProfessionalInterestInput,
    @CurrentUser() auth: AuthContext,
    @Req() req: Request,
  ): Promise<ProfessionalInterestDto> {
    return this.profile.registerProfessionalInterest(auth, body, getClientContext(req));
  }

  @Delete('professional-interest')
  @HttpCode(204)
  removeProfessionalInterest(
    @CurrentUser() auth: AuthContext,
    @Req() req: Request,
  ): Promise<void> {
    return this.profile.removeProfessionalInterest(auth, getClientContext(req));
  }

  // ---------------------------------------------------------- consentimientos

  @Get('consents')
  listConsents(@CurrentUser() auth: AuthContext): Promise<ConsentDto[]> {
    return this.consents.list(auth);
  }

  @Post('consents')
  @HttpCode(200)
  grantConsent(
    @Body(new ZodValidationPipe(grantConsentSchema)) body: GrantConsentInput,
    @CurrentUser() auth: AuthContext,
    @Req() req: Request,
  ): Promise<ConsentDto> {
    return this.consents.grant(auth, body, getClientContext(req));
  }

  @Delete('consents/:type')
  revokeConsent(
    @Param('type', new ZodValidationPipe(consentTypeSchema)) type: ConsentType,
    @CurrentUser() auth: AuthContext,
    @Req() req: Request,
  ): Promise<ConsentDto> {
    return this.consents.revoke(auth, type, getClientContext(req));
  }

  // --------------------------------------------------------------- privacidad

  @Throttle({ default: { limit: 3, ttl: 3_600_000 } })
  @Get('export')
  async exportData(
    @CurrentUser() auth: AuthContext,
    @Req() req: Request,
    @Res({ passthrough: true }) res: Response,
  ) {
    const data = await this.privacy.exportData(auth, getClientContext(req));
    res.setHeader(
      'Content-Disposition',
      `attachment; filename="worki-export-${new Date().toISOString().slice(0, 10)}.json"`,
    );
    // Datos personales: nunca deben quedar en cachés.
    res.setHeader('Cache-Control', 'no-store');
    return data;
  }

  @Throttle({ default: { limit: 5, ttl: 3_600_000 } })
  @Post('password')
  @HttpCode(204)
  changePassword(
    @Body(new ZodValidationPipe(changePasswordSchema)) body: ChangePasswordInput,
    @CurrentUser() auth: AuthContext,
    @Req() req: Request,
  ): Promise<void> {
    return this.security.changePassword(auth, body, getClientContext(req));
  }

  /** Eliminación inmediata. Exige la contraseña en el cuerpo. */
  @Throttle({ default: { limit: 3, ttl: 3_600_000 } })
  @Delete()
  @HttpCode(204)
  async deleteAccount(
    @Body(new ZodValidationPipe(deleteAccountSchema)) body: DeleteAccountInput,
    @CurrentUser() auth: AuthContext,
    @Req() req: Request,
    @Res({ passthrough: true }) res: Response,
  ): Promise<void> {
    await this.privacy.deleteAccount(auth, body.password, getClientContext(req));
    this.cookies.clear(res);
  }
}
