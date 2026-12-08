// AA Onboarding
import type { components } from "@/Api/OpenApi";

// General
export type ErrorSchema = components['schemas']['ErrorSchema']
export type MenuSchema = components['schemas']['MenuSchema']
export type ModalSchema = components['schemas']['ModalSchema']
export type UserData = components['schemas']['UserData']

// Checklist
export type ChecklistSchema = components['schemas']['ChecklistSchema']
export type ChecklistSectionSchema = components['schemas']['ChecklistSectionSchema']
export type ChecklistItemSchema = components['schemas']['ChecklistItemSchema']
export type ChecklistCharacterSchema = components['schemas']['ChecklistCharacterSchema']
export type ChecklistTickRequest = components['schemas']['ChecklistTickRequest']
export type ChecklistTickCharactersRequest = components['schemas']['ChecklistTickCharactersRequest']
export type ChecklistConfirmRequest = components['schemas']['ChecklistConfirmRequest']
export type MemberSchema = components['schemas']['MemberSchema']
