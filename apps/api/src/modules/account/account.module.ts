import { Module } from '@nestjs/common';
import { AuthModule } from '../auth/auth.module';
import { AccountSecurityService } from './account-security.service';
import { ConsentsService } from './consents.service';
import { MeController } from './me.controller';
import { PrivacyService } from './privacy.service';
import { ProfileService } from './profile.service';

@Module({
  imports: [AuthModule],
  controllers: [MeController],
  providers: [ProfileService, ConsentsService, PrivacyService, AccountSecurityService],
})
export class AccountModule {}
