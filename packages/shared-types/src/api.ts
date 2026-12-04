import type {
  AppMode,
  ConsentType,
  InterestArea,
  Locale,
  Platform,
  UserStatus,
} from './enums';

/** Formato uniforme de error de la API. */
export interface ApiErrorBody {
  statusCode: number;
  code: string;
  message: string;
  details?: unknown;
  requestId?: string;
  timestamp: string;
}

export interface UserDto {
  id: string;
  email: string;
  emailVerified: boolean;
  status: UserStatus;
  createdAt: string;
}

export interface ProfileDto {
  userId: string;
  displayName: string;
  timezone: string;
  locale: Locale;
  interests: InterestArea[];
  activeMode: AppMode | null;
  onboardingCompletedAt: string | null;
  remindersEnabled: boolean;
  /** Formato HH:mm. Debe venir junto con quietHoursEnd. */
  quietHoursStart: string | null;
  quietHoursEnd: string | null;
}

/** Respuesta de GET /me. */
export interface MeResponse {
  user: UserDto;
  profile: ProfileDto;
  /** Modalidades habilitadas para este usuario. */
  modes: AppMode[];
}

/** Estado actual de un consentimiento del usuario. */
export interface ConsentDto {
  type: ConsentType;
  /** Los consentimientos obligatorios no se pueden retirar sin eliminar la cuenta. */
  required: boolean;
  granted: boolean;
  version: string | null;
  grantedAt: string | null;
  revokedAt: string | null;
}

/** Interés registrado en WORKI Profesional. */
export interface ProfessionalInterestDto {
  registered: boolean;
  note: string | null;
  createdAt: string | null;
}

/** Tokens entregados en el cuerpo solo a clientes móviles (X-Worki-Client: mobile). */
export interface AuthTokens {
  accessToken: string;
  refreshToken: string;
  /** Segundos de vida del access token. */
  accessTokenExpiresIn: number;
}

/** Respuesta de register, login y refresh. La web recibe los tokens en cookies, no aquí. */
export interface AuthResponse {
  user: UserDto;
  modes: AppMode[];
  tokens?: AuthTokens;
}

/** Sesión activa de un usuario. `id` identifica la familia y no cambia al rotar el refresh token. */
export interface SessionDto {
  id: string;
  platform: Platform;
  userAgent: string | null;
  lastActiveAt: string;
  isCurrent: boolean;
}

/** Respuesta de GET /capabilities: qué funciones están realmente activas. */
export interface Capabilities {
  modes: { personal: boolean; professional: boolean };
  voice: { enabled: boolean; speechToText: boolean; textToSpeech: boolean; ai: boolean };
  features: { goals: boolean; wellness: boolean; social: boolean; reports: boolean };
}
