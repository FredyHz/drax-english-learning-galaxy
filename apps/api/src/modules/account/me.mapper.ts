import type {
  AppMode,
  InterestArea,
  Locale,
  MeResponse,
  ProfileDto,
} from '@worki/shared-types';
import { toUserDto } from '../auth/auth.mapper';
import type { UserRecord } from '../auth/auth.mapper';

export interface ProfileRecord {
  userId: string;
  displayName: string;
  timezone: string;
  locale: string;
  interests: string[];
  activeMode: AppMode | null;
  onboardingCompletedAt: Date | null;
  remindersEnabled: boolean;
  quietHoursStart: string | null;
  quietHoursEnd: string | null;
}

export type MeUserRecord = UserRecord & {
  profile: ProfileRecord | null;
  modeAccess: { mode: AppMode }[];
};

export function toProfileDto(profile: ProfileRecord): ProfileDto {
  return {
    userId: profile.userId,
    displayName: profile.displayName,
    timezone: profile.timezone,
    // Los valores se validan con Zod al escribirlos.
    locale: profile.locale as Locale,
    interests: profile.interests as InterestArea[],
    activeMode: profile.activeMode,
    onboardingCompletedAt: profile.onboardingCompletedAt?.toISOString() ?? null,
    remindersEnabled: profile.remindersEnabled,
    quietHoursStart: profile.quietHoursStart,
    quietHoursEnd: profile.quietHoursEnd,
  };
}

export function toMeResponse(user: MeUserRecord): MeResponse {
  if (!user.profile) {
    throw new Error('La cuenta no tiene perfil');
  }
  return {
    user: toUserDto(user),
    profile: toProfileDto(user.profile),
    modes: user.modeAccess.map((access) => access.mode),
  };
}
