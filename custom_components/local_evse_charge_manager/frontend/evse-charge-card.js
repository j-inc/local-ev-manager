/* EVSE Charge Card — built file, edit card/evse-charge-card.js and run scripts/build_card.py. Icons: Material Design Icons (Apache-2.0). */
/*
 * EVSE Charge Card — the dashboard card for EV Charge Manager.
 *
 *   type: custom:evse-charge-card
 *
 * This is also what used to be HMG Card, and Ioniq 5 Card before that:
 * custom:hmg-card and custom:ioniq5-card still work as aliases.
 *
 * It finds everything by itself from the integration's device and follows its
 * mode. Read-only: range, battery bar and status buttons. Charging control: also
 * the charger, and a charge-target slider with a Confirm button at the bottom.
 * Car data from the Hyundai / Kia Connect and ELM327 OBD-II BLE integrations is
 * used when the car is set up with them; anything missing is hidden.
 *
 * Served by the integration itself: there is nothing separate to install.
 */

const EVSE_CARD_VERSION = '0.2.0';
const DOMAIN = 'local_evse_charge_manager';

const ICONS = {"alertCircle":"M13,13H11V7H13M13,17H11V15H13M12,2A10,10 0 0,0 2,12A10,10 0 0,0 12,22A10,10 0 0,0 22,12A10,10 0 0,0 12,2Z","battery":"M16.67,4H15V2H9V4H7.33A1.33,1.33 0 0,0 6,5.33V20.67C6,21.4 6.6,22 7.33,22H16.67A1.33,1.33 0 0,0 18,20.67V5.33C18,4.6 17.4,4 16.67,4Z","batteryCharging":"M16.67,4H15V2H9V4H7.33A1.33,1.33 0 0,0 6,5.33V20.66C6,21.4 6.6,22 7.33,22H16.66C17.4,22 18,21.4 18,20.67V5.33C18,4.6 17.4,4 16.67,4M11,20V14.5H9L13,7V12.5H15","bluetooth":"M14.88,16.29L13,18.17V14.41M13,5.83L14.88,7.71L13,9.58M17.71,7.71L12,2H11V9.58L6.41,5L5,6.41L10.59,12L5,17.58L6.41,19L11,14.41V22H12L17.71,16.29L13.41,12L17.71,7.71Z","carBack":"M6,11L7,7H17L18,11M18.92,6C18.71,5.4 18.14,5 17.5,5H6.5C5.86,5 5.29,5.4 5.08,6L3,12V20A1,1 0 0,0 4,21H5A1,1 0 0,0 6,20V18H18V20A1,1 0 0,0 19,21H20A1,1 0 0,0 21,20V12L18.92,6M7,16H5V14H7V16M19,16H17V14H19V16M14,16H10V14H14V16Z","carBattery":"M4,3V6H1V20H23V6H20V3H14V6H10V3H4M3,8H21V18H3V8M15,10V12H13V14H15V16H17V14H19V12H17V10H15M5,12V14H11V12H5Z","carBrakeAlert":"M11,15H13V17H11V15M11,7H13V13H11V7M12,3A9,9 0 0,0 3,12A9,9 0 0,0 12,21A9,9 0 0,0 21,12A9,9 0 0,0 12,3M12,19C8.14,19 5,15.86 5,12C5,8.14 8.14,5 12,5C15.86,5 19,8.14 19,12C19,15.86 15.86,19 12,19M20.5,20.5C22.66,18.31 24,15.31 24,12C24,8.69 22.66,5.69 20.5,3.5L19.42,4.58C21.32,6.5 22.5,9.11 22.5,12C22.5,14.9 21.32,17.5 19.42,19.42L20.5,20.5M4.58,19.42C2.68,17.5 1.5,14.9 1.5,12C1.5,9.11 2.68,6.5 4.58,4.58L3.5,3.5C1.34,5.69 0,8.69 0,12C0,15.31 1.34,18.31 3.5,20.5L4.58,19.42Z","carDefrostFront":"M15,23C14.7,23 14.5,22.9 14.3,22.7C13.9,22.3 14,21.7 14.4,21.3V21.3C14.9,20.9 16.1,19.5 16.1,18.4C16.1,17.8 15.7,17.2 15.3,16.5C14.8,15.7 14.1,14.7 14.1,13.5C14.1,11.2 15.4,10.3 15.6,10.2C16.1,9.9 16.7,10.1 17,10.5C17.3,11 17.1,11.6 16.7,11.9V11.9C16.7,11.9 16.2,12.3 16.2,13.5C16.2,14.1 16.6,14.7 17,15.4C17.5,16.2 18.2,17.2 18.2,18.4C18.2,20.6 16.1,22.6 15.9,22.8C15.5,22.9 15.2,23 15,23M11.7,22.7C11.9,22.5 14,20.5 14,18.3C14,17.1 13.4,16.1 12.8,15.3C12.4,14.6 12,14 12,13.4C12,12.2 12.5,11.8 12.5,11.8V11.8C13,11.5 13.1,10.9 12.8,10.4C12.5,9.9 11.9,9.8 11.4,10.1C11.2,10.2 9.9,11.1 9.9,13.4C9.9,14.6 10.5,15.6 11.1,16.4C11.5,17.1 11.9,17.7 11.9,18.3C11.9,19.4 10.7,20.8 10.2,21.2V21.2C9.8,21.6 9.8,22.2 10.1,22.6C10.3,22.8 10.6,22.9 10.8,22.9C11.2,23 11.5,22.9 11.7,22.7M7.7,22.7C7.9,22.5 10,20.5 10,18.3C10,17.1 9.4,16.1 8.8,15.3C8.4,14.7 8,14.1 8,13.4C8,12.2 8.5,11.8 8.5,11.8V11.8C9,11.5 9.1,10.9 8.8,10.4C8.6,10 7.9,9.9 7.5,10.1C7.3,10.2 6,11.1 6,13.4C6,14.6 6.6,15.6 7.2,16.4C7.6,17.1 8,17.7 8,18.3C8,19.4 6.8,20.8 6.3,21.2V21.2C5.9,21.6 5.9,22.2 6.2,22.6C6.5,22.9 6.7,23 7,23C7.2,23 7.5,22.9 7.7,22.7M12,3C9.4,3 1,3.3 1,7C1,9.4 2.2,15.4 2.8,18H4L4.8,18H5V16H4.4C3.8,13.1 3,8.8 3,7C3,6 7.4,5 12,5C16.6,5 21,6 21,7C21,8.8 20.2,13.1 19.6,16H19V18H19.2L20,18H21.2C21.8,15.4 23,9.4 23,7C23,3.3 14.6,3 12,3Z","carDoor":"M19,14H16V16H19V14M22,21H3V11L11,3H21A1,1 0 0,1 22,4V21M11.83,5L5.83,11H20V5H11.83Z","carElectric":"M18.92 2C18.72 1.42 18.16 1 17.5 1H6.5C5.84 1 5.29 1.42 5.08 2L3 8V16C3 16.55 3.45 17 4 17H5C5.55 17 6 16.55 6 16V15H18V16C18 16.55 18.45 17 19 17H20C20.55 17 21 16.55 21 16V8L18.92 2M6.5 12C5.67 12 5 11.33 5 10.5S5.67 9 6.5 9 8 9.67 8 10.5 7.33 12 6.5 12M17.5 12C16.67 12 16 11.33 16 10.5S16.67 9 17.5 9 19 9.67 19 10.5 18.33 12 17.5 12M5 7L6.5 2.5H17.5L19 7H5M7 20H11V18L17 21H13V23L7 20Z","carTireAlert":"M11,13H13V15H11V13M11,5H13V11H11V5M17,4.76C18.86,6.19 20,8.61 20,11C20,14 18.33,16.64 15.86,18H8.14C5.67,16.64 4,14 4,11C4,8.61 5.09,6.17 7,4.76V2H5V3.86C3.15,5.68 2,8.2 2,11C2,13.8 3.15,16.32 5,18.14V22H7V20H9V22H11V20H13V22H15V20H17V22H19V18.14C20.85,16.32 22,13.8 22,11C22,8.2 20.85,5.68 19,3.86V2H17V4.76Z","carWindshield":"M22.63 15.5L20.21 5.85A1 1 0 0 0 19.14 5.1C17.8 5.24 14.14 5.5 12 5.5S6.2 5.24 4.86 5.1A1 1 0 0 0 3.79 5.85L1.37 15.5A1.5 1.5 0 0 0 2.55 17.36A61.5 61.5 0 0 0 12 18A61.5 61.5 0 0 0 21.45 17.36A1.5 1.5 0 0 0 22.63 15.5Z","check":"M21,7L9,19L3.5,13.5L4.91,12.09L9,16.17L19.59,5.59L21,7Z","clockOutline":"M12,20A8,8 0 0,0 20,12A8,8 0 0,0 12,4A8,8 0 0,0 4,12A8,8 0 0,0 12,20M12,2A10,10 0 0,1 22,12A10,10 0 0,1 12,22C6.47,22 2,17.5 2,12A10,10 0 0,1 12,2M12.5,7V12.25L17,14.92L16.25,16.15L11,13V7H12.5Z","close":"M19,6.41L17.59,5L12,10.59L6.41,5L5,6.41L10.59,12L5,17.59L6.41,19L12,13.41L17.59,19L19,17.59L13.41,12L19,6.41Z","cloudOutline":"M6.5 20Q4.22 20 2.61 18.43 1 16.85 1 14.58 1 12.63 2.17 11.1 3.35 9.57 5.25 9.15 5.88 6.85 7.75 5.43 9.63 4 12 4 14.93 4 16.96 6.04 19 8.07 19 11 20.73 11.2 21.86 12.5 23 13.78 23 15.5 23 17.38 21.69 18.69 20.38 20 18.5 20M6.5 18H18.5Q19.55 18 20.27 17.27 21 16.55 21 15.5 21 14.45 20.27 13.73 19.55 13 18.5 13H17V11Q17 8.93 15.54 7.46 14.08 6 12 6 9.93 6 8.46 7.46 7 8.93 7 11H6.5Q5.05 11 4.03 12.03 3 13.05 3 14.5 3 15.95 4.03 17 5.05 18 6.5 18M12 12Z","counter":"M4,4H20A2,2 0 0,1 22,6V18A2,2 0 0,1 20,20H4A2,2 0 0,1 2,18V6A2,2 0 0,1 4,4M4,6V18H11V6H4M20,18V6H18.76C19,6.54 18.95,7.07 18.95,7.13C18.88,7.8 18.41,8.5 18.24,8.75L15.91,11.3L19.23,11.28L19.24,12.5L14.04,12.47L14,11.47C14,11.47 17.05,8.24 17.2,7.95C17.34,7.67 17.91,6 16.5,6C15.27,6.05 15.41,7.3 15.41,7.3L13.87,7.31C13.87,7.31 13.88,6.65 14.25,6H13V18H15.58L15.57,17.14L16.54,17.13C16.54,17.13 17.45,16.97 17.46,16.08C17.5,15.08 16.65,15.08 16.5,15.08C16.37,15.08 15.43,15.13 15.43,15.95H13.91C13.91,15.95 13.95,13.89 16.5,13.89C19.1,13.89 18.96,15.91 18.96,15.91C18.96,15.91 19,17.16 17.85,17.63L18.37,18H20M8.92,16H7.42V10.2L5.62,10.76V9.53L8.76,8.41H8.92V16Z","evPlugCcs1":"M7.5 20C7.5 20.8 6.8 21.5 6 21.5S4.5 20.8 4.5 20 5.2 18.5 6 18.5 7.5 19.2 7.5 20M18 18.5C17.2 18.5 16.5 19.2 16.5 20S17.2 21.5 18 21.5 19.5 20.8 19.5 20 18.8 18.5 18 18.5M22 20C22 22.2 20.2 24 18 24H6C3.8 24 2 22.2 2 20S3.8 16 6 16H6.3C4.3 14.4 3 11.8 3 9C3 4 7 0 12 0S21 4 21 9C21 11.8 19.7 14.4 17.7 16H18C20.2 16 22 17.8 22 20M12 16C15.9 16 19 12.9 19 9S15.9 2 12 2 5 5.1 5 9 8.1 16 12 16M20 20C20 18.9 19.1 18 18 18H6C4.9 18 4 18.9 4 20S4.9 22 6 22H18C19.1 22 20 21.1 20 20M12.9 6.3C12.9 5.3 13.7 4.5 14.7 4.5S16.5 5.3 16.5 6.3 15.7 8.1 14.7 8.1 12.9 7.3 12.9 6.3M7.5 6.3C7.5 5.3 8.3 4.5 9.3 4.5S11.1 5.3 11.1 6.3 10.3 8.1 9.3 8.1 7.5 7.3 7.5 6.3M9.3 10.2C9.3 10.8 8.8 11.3 8.2 11.3C7.6 11.3 7.1 10.8 7.1 10.2S7.5 9 8.1 9C8.8 9 9.3 9.6 9.3 10.2M13.8 12.7C13.8 13.7 13 14.5 12 14.5S10.2 13.7 10.2 12.7 11 10.9 12 10.9 13.8 11.7 13.8 12.7M17 10.2C17 10.8 16.5 11.3 15.9 11.3C15.3 11.3 14.8 10.8 14.8 10.2S15.2 9 15.9 9C16.5 9 17 9.6 17 10.2","evStation":"M19.77,7.23L19.78,7.22L16.06,3.5L15,4.56L17.11,6.67C16.17,7.03 15.5,7.93 15.5,9A2.5,2.5 0 0,0 18,11.5C18.36,11.5 18.69,11.42 19,11.29V18.5A1,1 0 0,1 18,19.5A1,1 0 0,1 17,18.5V14A2,2 0 0,0 15,12H14V5A2,2 0 0,0 12,3H6A2,2 0 0,0 4,5V21H14V13.5H15.5V18.5A2.5,2.5 0 0,0 18,21A2.5,2.5 0 0,0 20.5,18.5V9C20.5,8.31 20.22,7.68 19.77,7.23M18,10A1,1 0 0,1 17,9A1,1 0 0,1 18,8A1,1 0 0,1 19,9A1,1 0 0,1 18,10M8,18V13.5H6L10,6V11H12L8,18Z","fan":"M12,11A1,1 0 0,0 11,12A1,1 0 0,0 12,13A1,1 0 0,0 13,12A1,1 0 0,0 12,11M12.5,2C17,2 17.11,5.57 14.75,6.75C13.76,7.24 13.32,8.29 13.13,9.22C13.61,9.42 14.03,9.73 14.35,10.13C18.05,8.13 22.03,8.92 22.03,12.5C22.03,17 18.46,17.1 17.28,14.73C16.78,13.74 15.72,13.3 14.79,13.11C14.59,13.59 14.28,14 13.88,14.34C15.87,18.03 15.08,22 11.5,22C7,22 6.91,18.42 9.27,17.24C10.25,16.75 10.69,15.71 10.89,14.79C10.4,14.59 9.97,14.27 9.65,13.87C5.96,15.85 2,15.07 2,11.5C2,7 5.56,6.89 6.74,9.26C7.24,10.25 8.29,10.68 9.22,10.87C9.41,10.39 9.73,9.97 10.14,9.65C8.15,5.96 8.94,2 12.5,2Z","flash":"M7,2V13H10V22L17,10H13L17,2H7Z","heartPulse":"M7.5,4A5.5,5.5 0 0,0 2,9.5C2,10 2.09,10.5 2.22,11H6.3L7.57,7.63C7.87,6.83 9.05,6.75 9.43,7.63L11.5,13L12.09,11.58C12.22,11.25 12.57,11 13,11H21.78C21.91,10.5 22,10 22,9.5A5.5,5.5 0 0,0 16.5,4C14.64,4 13,4.93 12,6.34C11,4.93 9.36,4 7.5,4V4M3,12.5A1,1 0 0,0 2,13.5A1,1 0 0,0 3,14.5H5.44L11,20C12,20.9 12,20.9 13,20L18.56,14.5H21A1,1 0 0,0 22,13.5A1,1 0 0,0 21,12.5H13.4L12.47,14.8C12.07,15.81 10.92,15.67 10.55,14.83L8.5,9.5L7.54,11.83C7.39,12.21 7.05,12.5 6.6,12.5H3Z","home":"M10,20V14H14V20H19V12H22L12,3L2,12H5V20H10Z","keyAlert":"M4 6.5C4 4 6 2 8.5 2S13 4 13 6.5C13 8.46 11.75 10.13 10 10.74V15H13V18H10V22H7V10.74C5.25 10.13 4 8.46 4 6.5M7 6.5C7 7.33 7.67 8 8.5 8S10 7.33 10 6.5 9.33 5 8.5 5 7 5.67 7 6.5M18 7H20V13H18M18 17H20V15H18","lightningBolt":"M11 15H6L13 1V9H18L11 23V15Z","lock":"M12,17A2,2 0 0,0 14,15C14,13.89 13.1,13 12,13A2,2 0 0,0 10,15A2,2 0 0,0 12,17M18,8A2,2 0 0,1 20,10V20A2,2 0 0,1 18,22H6A2,2 0 0,1 4,20V10C4,8.89 4.9,8 6,8H7V6A5,5 0 0,1 12,1A5,5 0 0,1 17,6V8H18M12,3A3,3 0 0,0 9,6V8H15V6A3,3 0 0,0 12,3Z","lockOpenVariant":"M18 1C15.24 1 13 3.24 13 6V8H4C2.9 8 2 8.89 2 10V20C2 21.11 2.9 22 4 22H16C17.11 22 18 21.11 18 20V10C18 8.9 17.11 8 16 8H15V6C15 4.34 16.34 3 18 3C19.66 3 21 4.34 21 6V8H23V6C23 3.24 20.76 1 18 1M10 13C11.1 13 12 13.89 12 15C12 16.11 11.11 17 10 17C8.9 17 8 16.11 8 15C8 13.9 8.9 13 10 13Z","mapMarker":"M12,11.5A2.5,2.5 0 0,1 9.5,9A2.5,2.5 0 0,1 12,6.5A2.5,2.5 0 0,1 14.5,9A2.5,2.5 0 0,1 12,11.5M12,2A7,7 0 0,0 5,9C5,14.25 12,22 12,22C12,22 19,14.25 19,9A7,7 0 0,0 12,2Z","mapMarkerDistance":"M6.5,8.11C5.61,8.11 4.89,7.39 4.89,6.5A1.61,1.61 0 0,1 6.5,4.89C7.39,4.89 8.11,5.61 8.11,6.5V6.5A1.61,1.61 0 0,1 6.5,8.11M6.5,2C4,2 2,4 2,6.5C2,9.87 6.5,14.86 6.5,14.86C6.5,14.86 11,9.87 11,6.5C11,4 9,2 6.5,2M17.5,8.11A1.61,1.61 0 0,1 15.89,6.5C15.89,5.61 16.61,4.89 17.5,4.89C18.39,4.89 19.11,5.61 19.11,6.5A1.61,1.61 0 0,1 17.5,8.11M17.5,2C15,2 13,4 13,6.5C13,9.87 17.5,14.86 17.5,14.86C17.5,14.86 22,9.87 22,6.5C22,4 20,2 17.5,2M17.5,16C16.23,16 15.1,16.8 14.68,18H9.32C8.77,16.44 7.05,15.62 5.5,16.17C3.93,16.72 3.11,18.44 3.66,20C4.22,21.56 5.93,22.38 7.5,21.83C8.35,21.53 9,20.85 9.32,20H14.69C15.24,21.56 16.96,22.38 18.5,21.83C20.08,21.28 20.9,19.56 20.35,18C19.92,16.8 18.78,16 17.5,16V16M17.5,20.5A1.5,1.5 0 0,1 16,19A1.5,1.5 0 0,1 17.5,17.5A1.5,1.5 0 0,1 19,19A1.5,1.5 0 0,1 17.5,20.5Z","pauseCircleOutline":"M13,16V8H15V16H13M9,16V8H11V16H9M12,2A10,10 0 0,1 22,12A10,10 0 0,1 12,22A10,10 0 0,1 2,12A10,10 0 0,1 12,2M12,4A8,8 0 0,0 4,12A8,8 0 0,0 12,20A8,8 0 0,0 20,12A8,8 0 0,0 12,4Z","powerPlug":"M16,7V3H14V7H10V3H8V7H8C7,7 6,8 6,9V14.5L9.5,18V21H14.5V18L18,14.5V9C18,8 17,7 16,7Z","powerPlugOff":"M20.84 22.73L15.31 17.2L14.5 18V21H9.5V18L6 14.5V9C6 8.7 6.1 8.41 6.25 8.14L1.11 3L2.39 1.73L22.11 21.46L20.84 22.73M18 14.5V9C18 8 17 7 16 7V3H14V7H10.2L17.85 14.65L18 14.5M10 3H8V4.8L10 6.8V3Z","refresh":"M17.65,6.35C16.2,4.9 14.21,4 12,4A8,8 0 0,0 4,12A8,8 0 0,0 12,20C15.73,20 18.84,17.45 19.73,14H17.65C16.83,16.33 14.61,18 12,18A6,6 0 0,1 6,12A6,6 0 0,1 12,6C13.66,6 15.14,6.69 16.22,7.78L13,11H20V4L17.65,6.35Z","restore":"M13,3A9,9 0 0,0 4,12H1L4.89,15.89L4.96,16.03L9,12H6A7,7 0 0,1 13,5A7,7 0 0,1 20,12A7,7 0 0,1 13,19C11.07,19 9.32,18.21 8.06,16.94L6.64,18.36C8.27,20 10.5,21 13,21A9,9 0 0,0 22,12A9,9 0 0,0 13,3Z","sineWave":"M16.5,21C13.5,21 12.31,16.76 11.05,12.28C10.14,9.04 9,5 7.5,5C4.11,5 4,11.93 4,12H2C2,11.63 2.06,3 7.5,3C10.5,3 11.71,7.25 12.97,11.74C13.83,14.8 15,19 16.5,19C19.94,19 20.03,12.07 20.03,12H22.03C22.03,12.37 21.97,21 16.5,21Z","snowflake":"M20.79,13.95L18.46,14.57L16.46,13.44V10.56L18.46,9.43L20.79,10.05L21.31,8.12L19.54,7.65L20,5.88L18.07,5.36L17.45,7.69L15.45,8.82L13,7.38V5.12L14.71,3.41L13.29,2L12,3.29L10.71,2L9.29,3.41L11,5.12V7.38L8.5,8.82L6.5,7.69L5.92,5.36L4,5.88L4.47,7.65L2.7,8.12L3.22,10.05L5.55,9.43L7.55,10.56V13.45L5.55,14.58L3.22,13.96L2.7,15.89L4.47,16.36L4,18.12L5.93,18.64L6.55,16.31L8.55,15.18L11,16.62V18.88L9.29,20.59L10.71,22L12,20.71L13.29,22L14.7,20.59L13,18.88V16.62L15.5,15.17L17.5,16.3L18.12,18.63L20,18.12L19.53,16.35L21.3,15.88L20.79,13.95M9.5,10.56L12,9.11L14.5,10.56V13.44L12,14.89L9.5,13.44V10.56Z","steering":"M13,19.92C14.8,19.7 16.35,18.95 17.65,17.65C18.95,16.35 19.7,14.8 19.92,13H16.92C16.7,14 16.24,14.84 15.54,15.54C14.84,16.24 14,16.7 13,16.92V19.92M10,8H14L17,11H19.92C19.67,9.05 18.79,7.38 17.27,6C15.76,4.66 14,4 12,4C10,4 8.24,4.66 6.73,6C5.21,7.38 4.33,9.05 4.08,11H7L10,8M11,19.92V16.92C10,16.7 9.16,16.24 8.46,15.54C7.76,14.84 7.3,14 7.08,13H4.08C4.3,14.77 5.05,16.3 6.35,17.6C7.65,18.9 9.2,19.67 11,19.92M12,2C14.75,2 17.1,3 19.05,4.95C21,6.9 22,9.25 22,12C22,14.75 21,17.1 19.05,19.05C17.1,21 14.75,22 12,22C9.25,22 6.9,21 4.95,19.05C3,17.1 2,14.75 2,12C2,9.25 3,6.9 4.95,4.95C6.9,3 9.25,2 12,2Z","thermometer":"M15 13V5A3 3 0 0 0 9 5V13A5 5 0 1 0 15 13M12 4A1 1 0 0 1 13 5V8H11V5A1 1 0 0 1 12 4Z","thermometerLines":"M17 3H21V5H17V3M17 7H21V9H17V7M17 11H21V13H17.75L17 12.1V11M21 15V17H19C19 16.31 18.9 15.63 18.71 15H21M7 3V5H3V3H7M7 7V9H3V7H7M7 11V12.1L6.25 13H3V11H7M3 15H5.29C5.1 15.63 5 16.31 5 17H3V15M15 13V5C15 3.34 13.66 2 12 2S9 3.34 9 5V13C6.79 14.66 6.34 17.79 8 20S12.79 22.66 15 21 17.66 16.21 16 14C15.72 13.62 15.38 13.28 15 13M12 4C12.55 4 13 4.45 13 5V8H11V5C11 4.45 11.45 4 12 4Z","tuneVertical":"M7 3H5V9H7V3M19 3H17V13H19V3M3 13H5V21H7V13H9V11H3V13M15 7H13V3H11V7H9V9H15V7M11 21H13V11H11V21M15 15V17H17V21H19V17H21V15H15Z","wiperWash":"M13,6C13,5.7 13.1,4.6 13.8,3.8L12,2.4L10.2,3.9C10.9,4.6 11,5.7 11,6C4.7,6.4 2,11 2,11L9,18C9,18 9.7,16.7 11,16.2V18.3C10.4,18.6 10,19.3 10,20A2,2 0 0,0 12,22A2,2 0 0,0 14,20C14,19.3 13.6,18.6 13,18.3V16.2C14.3,16.7 15,18 15,18L22,11C22,11 19.3,6.5 13,6M11,14.1C10.2,14.3 9.5,14.6 8.9,15.1L4.7,10.9C5.8,9.8 7.8,8.3 11,8.1V14.1M15.1,15.1C14.5,14.7 13.8,14.3 13,14.1V8.1C16.2,8.4 18.2,9.8 19.3,10.9L15.1,15.1M18,1.3L17.3,3.2C16.6,2.9 15.5,2.9 14.7,3.2L14,1.3C15.2,0.9 16.8,0.9 18,1.3M21,6H19C19,6 19,4.7 18.2,3.9L19.7,2.6C21,4 21,5.9 21,6M4.2,2.6L5.7,3.9C5,4.7 5,6 5,6H3C3,5.9 3,4 4.2,2.6M10,1.3L9.3,3.2C8.6,2.9 7.5,2.9 6.7,3.2L6,1.3C7.2,0.9 8.8,0.9 10,1.3Z"};

/* The manager's own entities: slot: [domain, translation_key] */
const MGR = {
  status: ['sensor', 'status'],
  soc: ['sensor', 'state_of_charge'],
  target: ['sensor', 'charge_target'],
  completion: ['sensor', 'estimated_completion'],
  charger_state: ['sensor', 'charger_state'],
  requested: ['number', 'requested_target'],
  daily: ['number', 'daily_limit'],
  car: ['number', 'car_limit'],
  managed: ['switch', 'managed'],
  trip: ['binary_sensor', 'trip_active'],
  held: ['binary_sensor', 'holding'],
};

/* kia_uvo entities. slot: [domain, translation_key, default entity-id suffix] */
const SLOTS = {
  battery:         ['sensor', 'ev_battery_percentage', 'ev_battery_level'],
  range:           ['sensor', 'ev_driving_range', 'ev_range'],
  total_range:     ['sensor', 'total_driving_range', 'total_driving_range'],
  charging:        ['binary_sensor', 'ev_battery_is_charging', 'ev_battery_charge'],
  plugged:         ['binary_sensor', 'ev_battery_is_plugged_in', 'ev_battery_plug'],
  charge_time:     ['sensor', 'ev_estimated_current_charge_duration', 'estimated_charge_duration'],
  charge_power:    ['sensor', 'ev_charging_power', 'ev_charging_power'],
  limit_ac:        ['number', 'ev_charge_limits_ac', 'ac_charging_limit'],
  limit_dc:        ['number', 'ev_charge_limits_dc', 'dc_charging_limit'],
  lock:            ['lock', 'door_lock', 'door_lock'],
  unlocked:        ['binary_sensor', 'is_locked', 'locked'],
  climate_on:      ['binary_sensor', 'air_control_is_on', 'air_conditioner'],
  set_temp:        ['sensor', 'air_temperature', 'set_temperature'],
  defrost:         ['binary_sensor', 'defrost_is_on', 'defrost'],
  engine:          ['binary_sensor', 'engine_is_running', 'engine'],
  aux_battery:     ['sensor', 'car_battery_percentage', 'car_battery_level'],
  aux_fault:       ['binary_sensor', 'battery_auxiliary_fail_warning_is_on', '12v_battery_fault'],
  outside_temp:    ['sensor', 'outside_temperature', 'outside_temperature'],
  odometer:        ['sensor', 'odometer', 'odometer'],
  soh:             ['sensor', 'ev_battery_soh_percentage', 'ev_battery_state_of_health'],
  tires:           ['binary_sensor', 'tire_pressure_all_warning_is_on', 'tire_pressure_all'],
  smart_key:       ['binary_sensor', 'smart_key_battery_warning_is_on', 'smart_key_battery_warning'],
  washer:          ['binary_sensor', 'washer_fluid_warning_is_on', 'washer_fluid_warning'],
  brake_fluid:     ['binary_sensor', 'brake_fluid_warning_is_on', 'brake_fluid_warning'],
  location:        ['device_tracker', 'location', 'location'],
  geocode:         ['sensor', 'geocode_name', 'geocoded_location'],
  updated:         ['sensor', 'last_updated_at', 'last_updated_at'],
  door_fl:         ['binary_sensor', 'front_left_door_is_open', 'front_left_door'],
  door_fr:         ['binary_sensor', 'front_right_door_is_open', 'front_right_door'],
  door_rl:         ['binary_sensor', 'back_left_door_is_open', 'back_left_door'],
  door_rr:         ['binary_sensor', 'back_right_door_is_open', 'back_right_door'],
  trunk:           ['binary_sensor', 'trunk_is_open', 'trunk'],
  hood:            ['binary_sensor', 'hood_is_open', 'hood'],
  sunroof:         ['binary_sensor', 'sunroof_is_open', 'sunroof'],
  charge_port:     ['binary_sensor', 'ev_charge_port_door_is_open', 'ev_charge_port'],
  win_fl:          ['binary_sensor', 'front_left_window_is_open', 'front_left_window'],
  win_fr:          ['binary_sensor', 'front_right_window_is_open', 'front_right_window'],
  win_rl:          ['binary_sensor', 'back_left_window_is_open', 'back_left_window'],
  win_rr:          ['binary_sensor', 'back_right_window_is_open', 'back_right_window'],
};

/* OBD-II slots the integration reports in the status sensor's attributes */
const OBD_SLOTS = ['soc', 'soh', 'aux_voltage', 'odometer', 'battery_temp', 'hv_voltage', 'hv_current', 'adapter_state'];
/* Charger slots, likewise */
const CHARGER_SLOTS = ['status', 'power', 'energy', 'energy_session', 'current', 'control'];

const OPENINGS = {
  door_fl: 'Driver door', door_fr: 'Passenger door', door_rl: 'Rear door', door_rr: 'Rear door',
  trunk: 'Liftgate', hood: 'Hood', sunroof: 'Sunroof',
  win_fl: 'Window', win_fr: 'Window', win_rl: 'Window', win_rr: 'Window',
};

const DEFAULT_CHIPS = ['alerts', 'charger', 'source', 'lock', 'climate', 'aux_battery', 'location', 'outside_temp', 'odometer', 'soh', 'updated'];
const CHIP_LABELS = {
  alerts: 'Alerts', charger: 'Charger', source: 'Battery data source', lock: 'Lock', climate: 'Climate',
  aux_battery: '12V battery', location: 'Location', outside_temp: 'Outside temperature', odometer: 'Odometer',
  soh: 'Battery health', updated: 'Last updated',
};

const CHARGER_TEXT = {
  unknown: 'Charger', unavailable: 'Charger offline', unplugged: 'Charger ready', plugged: 'Plugged in',
  charging: 'Charging', suspended_ev: 'Paused by car', suspended_evse: 'Paused', faulted: 'Charger fault',
};
const SOURCE_TEXT = { obd_ble: 'OBD', kia_uvo: 'Cloud', entity: 'Sensor' };
const SOURCE_ICON = { obd_ble: 'bluetooth', kia_uvo: 'cloudOutline', entity: 'tuneVertical' };

/* labels for the entity overrides in the visual editor */
const ENTITY_LABELS = {
  battery: 'Battery level', range: 'EV range', total_range: 'Total range', charging: 'Charging',
  plugged: 'Plugged in', charge_time: 'Charge time remaining', charge_power: 'Charging power',
  limit_ac: 'AC charge limit', limit_dc: 'DC charge limit', lock: 'Door lock', unlocked: 'Locked sensor',
  climate_on: 'Climate on', set_temp: 'Climate set temperature', defrost: 'Defrost', engine: 'Ready (engine)',
  aux_battery: '12V battery level', aux_fault: '12V battery fault', outside_temp: 'Outside temperature',
  odometer: 'Odometer', soh: 'Battery health', tires: 'Tire pressure warning', smart_key: 'Key fob battery warning',
  washer: 'Washer fluid warning', brake_fluid: 'Brake fluid warning', location: 'Location', geocode: 'Address',
  updated: 'Last updated', door_fl: 'Front left door', door_fr: 'Front right door', door_rl: 'Rear left door',
  door_rr: 'Rear right door', trunk: 'Liftgate', hood: 'Hood', sunroof: 'Sunroof', charge_port: 'Charge port door',
  win_fl: 'Front left window', win_fr: 'Front right window', win_rl: 'Rear left window', win_rr: 'Rear right window',
};

/* An original, stylised crossover — swap in a photo of your own car with `image:` */
const CAR_SVG = `
<svg viewBox="0 20 400 150" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
  <defs>
    <linearGradient id="ev-body" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#ffffff"/>
      <stop offset=".55" stop-color="#f5f3ef"/>
      <stop offset="1" stop-color="#d9d5ce"/>
    </linearGradient>
    <linearGradient id="ev-glass" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#3b4149"/>
      <stop offset=".5" stop-color="#1f2328"/>
      <stop offset="1" stop-color="#2c3138"/>
    </linearGradient>
    <linearGradient id="ev-rim" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#e6e8ea"/>
      <stop offset="1" stop-color="#9ba0a6"/>
    </linearGradient>
    <linearGradient id="ev-beam" x1="1" y1="0" x2="0" y2="0">
      <stop offset="0" stop-color="#fff4dc" stop-opacity=".55"/>
      <stop offset="1" stop-color="#fff4dc" stop-opacity="0"/>
    </linearGradient>
    <radialGradient id="ev-pool-red" cx=".5" cy=".5" r=".5">
      <stop offset="0" stop-color="#ff3b2f" stop-opacity=".45"/>
      <stop offset="1" stop-color="#ff3b2f" stop-opacity="0"/>
    </radialGradient>
    <filter id="ev-bloom" x="-50%" y="-200%" width="200%" height="500%">
      <feGaussianBlur stdDeviation="3.2"/>
    </filter>
    <radialGradient id="ev-shadow" cx=".5" cy=".5" r=".5">
      <stop offset="0" stop-color="#000" stop-opacity=".4"/>
      <stop offset="1" stop-color="#000" stop-opacity="0"/>
    </radialGradient>
    <g id="ev-wheel">
      <circle r="31" fill="#1b1c1e"/>
      <circle r="28.6" fill="none" stroke="#2d2e31" stroke-width="2"/>
      <circle r="21.5" fill="url(#ev-rim)"/>
      <g fill="#7b8188">
        <path d="M0-19 L3.8-5 L-3.8-5Z"/>
        <path d="M0-19 L3.8-5 L-3.8-5Z" transform="rotate(72)"/>
        <path d="M0-19 L3.8-5 L-3.8-5Z" transform="rotate(144)"/>
        <path d="M0-19 L3.8-5 L-3.8-5Z" transform="rotate(216)"/>
        <path d="M0-19 L3.8-5 L-3.8-5Z" transform="rotate(288)"/>
      </g>
      <circle r="21.5" fill="none" stroke="#fff" stroke-opacity=".35" stroke-width="1"/>
      <circle r="4.8" fill="#2b2c2f"/>
    </g>
  </defs>
  <ellipse cx="202" cy="161" rx="188" ry="9" fill="url(#ev-shadow)"/>
  <path d="M34 128 C28 126 26 116 27 106 C28 98 34 93 44 91 L122 80 C132 78 140 74 148 68 L176 48
           C181 44.5 187 43 194 43 L330 41 C342 41 350 44 355 51 L372 78 C377 86 379 100 377 114
           C376 122 371 127 362 128 L340 128 A40 40 0 0 0 260 128 L138 128 A40 40 0 0 0 58 128
           L44 128 C39 128 36 128.5 34 128 Z"
        fill="url(#ev-body)" stroke="#000" stroke-opacity=".10" stroke-width="1"/>
  <path d="M156 70 L178 50.5 C183 47 188 46.5 195 46.5 L327 44.5 C337 44.5 343 47 347 53 L360 74
           C361.5 76.5 360 78 357 78 L160 78 C155 78 153 73 156 70 Z" fill="url(#ev-glass)"/>
  <path d="M186 50 L236 49 L216 77 L170 77 Z" fill="#fff" opacity=".07"/>
  <rect x="246" y="45.5" width="7" height="32.5" fill="#15171a"/>
  <rect x="314" y="44.5" width="6" height="33.5" fill="#15171a"/>
  <path d="M155 72 L170 69.5 C172 69.2 173.5 70.5 173.5 72.5 L173 76 L157 77.5 C155 77.6 154 76 154.5 74 Z" fill="#1d1f22"/>
  <path d="M50 100 L372 94" stroke="#000" stroke-opacity=".07" stroke-width="1.2" fill="none"/>
  <path d="M155 79 C151 96 150 110 152 122" stroke="#000" stroke-opacity=".14" fill="none"/>
  <path d="M249 79 L251 122" stroke="#000" stroke-opacity=".14" fill="none"/>
  <path d="M318 79 C318 86 319 90 321 93" stroke="#000" stroke-opacity=".14" fill="none"/>
  <rect x="192" y="86" width="18" height="3" rx="1.5" fill="#000" opacity=".16"/>
  <rect x="274" y="85.5" width="18" height="3" rx="1.5" fill="#000" opacity=".16"/>
  <path d="M138 128 L260 128 L260 120.5 L138 122.5 Z" fill="#2a2b2e"/>
  <path d="M56 128 A42 42 0 0 1 140 128" stroke="#2a2b2e" stroke-width="5" fill="none"/>
  <path d="M258 128 A42 42 0 0 1 342 128" stroke="#2a2b2e" stroke-width="5" fill="none"/>
  <path d="M29 116 C30 122 33 126 40 127.5 L58 128 L58 121 L31 118 Z" fill="#2a2b2e"/>
  <path d="M342 128 L362 128 C371 127 376 122 377 114 L342 120.5 Z" fill="#2a2b2e"/>
  <path d="M30 99 L58 94.5" stroke="#fffdf6" stroke-width="3.2" stroke-linecap="round"/>
  <path d="M30 101.4 L58 96.9" stroke="#000" stroke-opacity=".16" stroke-width=".8" stroke-linecap="round"/>
  <path d="M366 70 L375 86" stroke="#8f2f28" stroke-width="3.2" stroke-linecap="round"/>
  <g class="lamp lamp-head">
    <path d="M30 95 L0 86 L0 116 L30 103 Z" fill="url(#ev-beam)"/>
    <path d="M30 99 L58 94.5" stroke="#fff3d6" stroke-width="7" stroke-linecap="round" filter="url(#ev-bloom)"/>
    <path d="M30 99 L58 94.5" stroke="#ffffff" stroke-width="3.2" stroke-linecap="round"/>
  </g>
  <g class="lamp lamp-tail">
    <ellipse cx="380" cy="80" rx="20" ry="16" fill="url(#ev-pool-red)"/>
    <path d="M366 70 L375 86" stroke="#ff3b2f" stroke-width="7" stroke-linecap="round" filter="url(#ev-bloom)"/>
    <path d="M366 70 L375 86" stroke="#ff5a48" stroke-width="3.2" stroke-linecap="round"/>
  </g>
  <use href="#ev-wheel" x="98" y="130"/>
  <use href="#ev-wheel" x="300" y="130"/>
</svg>`;

const css = String.raw;

const STYLES = css`
  :host {
    --ev-accent: #e8964a;
    --ev-low: #e0604c;
    --ev-warn: #e0604c;
    --ev-ok: #6fae7c;
    --ev-radius: var(--bubble-border-radius, 32px);
    --ev-bg: var(--bubble-main-background-color, var(--background-color-2, var(--secondary-background-color, #eceae6)));
    --ev-surface: var(--bubble-secondary-background-color, var(--card-background-color, var(--ha-card-background, #fff)));
    --ev-text: var(--primary-text-color, #1c1b1a);
    display: block;
  }
  * { box-sizing: border-box; -webkit-tap-highlight-color: transparent; }
  ha-card, .card {
    position: relative;
    display: flex;
    flex-direction: column;
    gap: 8px;
    padding: 8px;
    border-radius: var(--ev-radius);
    background: color-mix(in srgb, var(--ev-bg) 95%, var(--ev-accent));
    border: var(--bubble-border, none);
    box-shadow: var(--bubble-box-shadow, none);
    color: var(--ev-text);
    overflow: hidden;
    font-family: var(--ha-font-family-body, var(--paper-font-body1_-_font-family, inherit));
    user-select: none;
    -webkit-user-select: none;
  }

  /* hero */
  .hero {
    position: relative;
    display: flex;
    align-items: stretch;
    min-height: 104px;
    cursor: pointer;
    border-radius: calc(var(--ev-radius) - 8px);
  }
  .hero-text {
    position: relative;
    z-index: 2;
    display: flex;
    flex-direction: column;
    justify-content: center;
    gap: 2px;
    padding: 6px 0 4px 12px;
    min-width: 0;
    /* narrow fixed column sized for the range; a longer status line spills over the car */
    flex: 0 0 var(--ev-text-width, 108px);
  }
  .name {
    font-size: 12px;
    font-weight: 600;
    letter-spacing: .08em;
    text-transform: uppercase;
    opacity: .55;
    white-space: nowrap;
  }
  .range { display: flex; align-items: baseline; gap: 4px; line-height: 1; margin-top: 6px; }
  .range-val {
    font-size: 38px;
    font-weight: 300;
    letter-spacing: -.03em;
    font-variant-numeric: tabular-nums;
  }
  .range-unit { font-size: 14px; font-weight: 500; opacity: .6; }
  .status {
    display: flex; align-items: center; gap: 6px;
    margin-top: 3px;
    font-size: 12px; font-weight: 500;
    white-space: nowrap;
  }
  .status-text {
    opacity: .75;
    text-shadow: 0 0 4px var(--ev-bg), 0 0 8px var(--ev-bg), 0 0 12px var(--ev-bg);
  }
  .status { width: max-content; }
  .dot {
    position: relative;
    width: 8px; height: 8px; border-radius: 50%;
    background: color-mix(in srgb, var(--ev-text) 35%, transparent);
    flex: none;
  }
  .state-charging .dot, .state-plugged .dot, .state-climate .dot, .state-ready .dot { background: var(--ev-accent); }
  .state-charging .dot::after {
    content: ''; position: absolute; inset: -4px; border-radius: 50%;
    border: 2px solid var(--ev-accent);
    animation: ping 1.8s cubic-bezier(0, 0, .2, 1) infinite;
  }

  .car-wrap {
    position: relative;
    /* fixed share of the card, so the car never resizes with the status text */
    flex: 1 1 auto;
    min-width: 0;
    margin: -2px -4px -4px 4px;
  }
  .car {
    position: absolute; inset: 0;
    display: flex; align-items: flex-end; justify-content: flex-end;
  }
  .car-box { position: relative; width: 95%; max-width: 285px; }
  .car-box svg, .car-box img {
    display: block; width: 100%; height: auto;
    filter: drop-shadow(0 6px 10px rgba(60, 40, 20, .12));
  }
  /* headlight wash across the text, dark mode only */
  .hero-beam {
    position: absolute; inset: -8px 0 -8px -8px;
    z-index: 1; pointer-events: none;
    filter: blur(7px);
    mix-blend-mode: screen;
    opacity: 0;
    transition: opacity .6s ease;
  }
  .hero-beam i {
    position: absolute; inset: 0;
    background: radial-gradient(ellipse 95% 85% at var(--hx, 80%) var(--hy, 60%),
      rgba(255, 240, 212, .30), rgba(255, 238, 206, .12) 45%, rgba(255, 236, 200, 0) 80%);
    clip-path: polygon(var(--hx, 80%) calc(var(--hy, 60%) - 2px), 0 calc(var(--hy, 60%) - 78px),
      0 calc(var(--hy, 60%) + 60px), var(--hx, 80%) calc(var(--hy, 60%) + 3px));
  }
  .dark .hero-beam { opacity: 1; animation: lamp-on 1.3s ease-out both; }
  .hero-text .name, .hero-text .range, .hero-text .status-text { transition: text-shadow .8s ease, color .8s ease; }
  .dark .hero-text .range {
    color: #fff6e8;
    text-shadow: -3px -1px 2px rgba(0, 0, 0, .55), -9px -2px 8px rgba(0, 0, 0, .35);
  }
  .dark .hero-text .name { text-shadow: -2px -1px 2px rgba(0, 0, 0, .5), -6px -2px 6px rgba(0, 0, 0, .3); }
  .dark .hero-text .status-text { text-shadow: -2px -1px 2px rgba(0, 0, 0, .5), -6px -2px 6px rgba(0, 0, 0, .3), 0 0 8px var(--ev-bg), 0 0 14px var(--ev-bg); }

  /* car on the left, text on the right */
  .car-left .hero { flex-direction: row-reverse; }
  .car-left .hero-text { margin-top: -4px; padding: 0 12px 4px 0; align-items: flex-end; text-align: right; }
  .car-left .car-wrap { margin: -4px 4px -4px 2px; }
  .car-left { padding-top: 6px; }
  .car-left .hero { min-height: 98px; }
  .car-left .car { justify-content: flex-start; }
  .car-left .hero-beam { inset: -8px -8px -8px 0; }
  .car-left .hero-beam i {
    clip-path: polygon(var(--hx, 20%) calc(var(--hy, 60%) - 2px), 100% calc(var(--hy, 60%) - 78px),
      100% calc(var(--hy, 60%) + 60px), var(--hx, 20%) calc(var(--hy, 60%) + 3px));
  }
  .car-left.dark .hero-text .range { text-shadow: 3px -1px 2px rgba(0, 0, 0, .55), 9px -2px 8px rgba(0, 0, 0, .35); }
  .car-left.dark .hero-text .name { text-shadow: 2px -1px 2px rgba(0, 0, 0, .5), 6px -2px 6px rgba(0, 0, 0, .3); }
  .car-left.dark .hero-text .status-text { text-shadow: 2px -1px 2px rgba(0, 0, 0, .5), 6px -2px 6px rgba(0, 0, 0, .3), 0 0 8px var(--ev-bg), 0 0 14px var(--ev-bg); }

  .glow {
    position: absolute;
    left: 6%; right: 2%; bottom: -10%; height: 70%;
    background: radial-gradient(50% 50% at 50% 60%, color-mix(in srgb, var(--ev-accent) 55%, transparent), transparent 70%);
    opacity: 0;
    transition: opacity 1.2s ease;
    pointer-events: none;
  }
  .plugged .glow { opacity: .35; }
  .state-charging .glow { opacity: .8; animation: breathe 3.2s ease-in-out infinite; }
  .port {
    position: absolute;
    width: 10px; height: 10px; margin: -5px 0 0 -5px;
    border-radius: 50%;
    background: var(--ev-accent);
    box-shadow: 0 0 10px 2px color-mix(in srgb, var(--ev-accent) 70%, transparent);
    opacity: 0; transform: scale(.4);
    transition: opacity .6s ease, transform .6s ease;
    pointer-events: none;
  }
  .plugged .port { opacity: 1; transform: scale(1); }
  .car-box svg { overflow: visible; }
  .lamp { opacity: 0; transition: opacity .6s ease; }
  .lamp-dot {
    position: absolute;
    transform: translate(-50%, -50%);
    pointer-events: none;
  }
  .lamp-dot.head {
    width: var(--w, 8%); aspect-ratio: 3.6;
    border-radius: 50%;
    background: radial-gradient(closest-side, #fff 0%, #fdfaf2 45%, rgba(255, 243, 214, .55) 72%, transparent 100%);
    box-shadow: 0 0 10px 3px rgba(255, 243, 214, .6), 0 0 24px 8px rgba(255, 243, 214, .22);
  }
  .lamp-dot.tail {
    width: var(--w, 2.4%); aspect-ratio: .5;
    border-radius: 40%;
    background: radial-gradient(closest-side, #ffd6cf 0%, #ff4b3a 45%, rgba(255, 40, 28, .45) 75%, transparent 100%);
    box-shadow: 0 0 9px 3px rgba(255, 50, 36, .65), 0 0 22px 8px rgba(255, 40, 28, .25);
  }
  .beam {
    position: absolute; top: 50%; width: 520%; aspect-ratio: 2.4;
    background: linear-gradient(90deg, rgba(255, 244, 220, .5), rgba(255, 244, 220, 0) 85%);
    clip-path: polygon(0 42%, 100% 0, 100% 100%, 0 58%);
    filter: blur(3px);
  }
  .to-right .beam { left: 60%; transform: translateY(-40%); }
  .to-left .beam { right: 60%; transform: translateY(-40%) scaleX(-1); }
  .car-box.has-img::before {
    content: ''; position: absolute; left: 3%; right: 3%; bottom: -3%; height: 12%;
    background: radial-gradient(closest-side, rgba(0, 0, 0, .4), transparent);
  }
  .car-box img { transition: filter 1s ease; }
  .dark .car-box img { filter: drop-shadow(0 6px 10px rgba(0, 0, 0, .25)) brightness(.84); }
  .dark .lamp { opacity: 1; animation: lamp-on 1.1s ease-out both; }
  .dark .lamp-tail, .dark .lamp-dot.tail { animation-delay: .25s; }
  .state-charging .port::after {
    content: ''; position: absolute; inset: -6px; border-radius: 50%;
    border: 2px solid var(--ev-accent);
    animation: ping 1.8s cubic-bezier(0, 0, .2, 1) infinite;
  }

  /* battery pill — the Bubble slider look */
  .pill {
    position: relative;
    display: flex; align-items: center;
    height: 50px;
    border-radius: 25px;
    background: var(--ev-surface);
    overflow: hidden;
    cursor: pointer;
  }
  .fill {
    position: absolute; inset: 0 auto 0 0;
    width: 50px;
    background: linear-gradient(90deg,
      color-mix(in srgb, var(--ev-fill, var(--ev-accent)) 42%, transparent),
      color-mix(in srgb, var(--ev-fill, var(--ev-accent)) 78%, transparent));
    border-radius: 0 25px 25px 0;
    transition: width 1.4s cubic-bezier(.2, .8, .2, 1), background .6s ease;
    overflow: hidden;
  }
  .low .fill { --ev-fill: var(--ev-low); }
  .shimmer {
    position: absolute; inset: 0;
    background: linear-gradient(100deg, transparent 0%, transparent 35%,
      rgba(255, 255, 255, .55) 50%, transparent 65%, transparent 100%);
    background-size: 220% 100%;
    opacity: 0;
    mix-blend-mode: soft-light;
  }
  .state-charging .shimmer { opacity: 1; animation: sweep 2.4s linear infinite; }
  /* charge limit bars: solid for AC, dashed for DC; they sit at the limit and never follow the fill */
  .limit {
    position: absolute; top: 12px; bottom: 12px; width: 3px; margin-left: -1.5px;
    border-radius: 2px;
    background: var(--ev-text);
    opacity: 0;
    transition: opacity .4s ease;
  }
  .limit.dc {
    border-radius: 0;
    background: repeating-linear-gradient(to bottom, var(--ev-text) 0 3px, transparent 3px 6px);
  }
  .limit.show { opacity: .4; }
  .state-charging .limit.show { animation: limit-flash 1.6s ease-in-out infinite; }

  .icon-wrap {
    position: relative; z-index: 1;
    display: flex; align-items: center; justify-content: center;
    width: 38px; height: 38px; margin: 6px; flex: none;
    border-radius: 50%;
    background: var(--ev-surface);
  }
  .state-charging .icon-wrap { animation: halo 2.4s ease-out infinite; }
  .bat { width: 22px; height: 22px; overflow: visible; }
  .bat .shell { fill: none; stroke: var(--ev-text); stroke-opacity: .7; stroke-width: 1.6; }
  .bat .cap { fill: var(--ev-text); opacity: .7; }
  .bat .level { fill: var(--ev-accent); transition: y 1.2s ease, height 1.2s ease; }
  .low .bat .level { fill: var(--ev-low); }
  .bat .bolt { fill: var(--ev-text); opacity: 0; transition: opacity .4s ease; }
  .state-charging .bat .bolt { opacity: 1; }
  .state-charging .bat .level { animation: level-pulse 2.4s ease-in-out infinite; }

  .pill-text {
    position: relative; z-index: 1;
    display: flex; flex-direction: column; justify-content: center;
    min-width: 0; flex: 1 1 auto;
    margin-inline: 4px 8px;
    line-height: 18px;
  }
  .pct { font-size: 15px; font-weight: 700; font-variant-numeric: tabular-nums; }
  .pct small { font-size: 12px; font-weight: 600; opacity: .7; margin-left: 1px; }
  .sub { font-size: 12px; opacity: .72; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .pill-right {
    position: relative; z-index: 1;
    display: none; flex-direction: column; align-items: flex-end; justify-content: center;
    margin-right: 16px; line-height: 16px; white-space: nowrap;
  }
  .state-charging .pill-right.has { display: flex; }
  .pill-right b { font-size: 14px; font-weight: 700; font-variant-numeric: tabular-nums; }
  .pill-right span { font-size: 11px; opacity: .65; }

  /* chips — Bubble sub-buttons */
  .chips-scroll {
    position: relative;
    margin: 0 -8px;
    padding: 0 8px;
    overflow-x: auto;
    scrollbar-width: none;
    -webkit-mask-image: linear-gradient(90deg, transparent 0, #000 8px, #000 calc(100% - 22px), transparent);
            mask-image: linear-gradient(90deg, transparent 0, #000 8px, #000 calc(100% - 22px), transparent);
  }
  .chips-scroll::-webkit-scrollbar { display: none; }
  .chips-scroll.empty { display: none; }
  .chips { display: flex; gap: 6px; width: max-content; padding-right: 16px; }
  .chip {
    display: inline-flex; align-items: center; gap: 5px;
    height: 34px; padding: 0 12px 0 9px;
    border-radius: var(--bubble-sub-button-border-radius, 17px);
    background: var(--bubble-sub-button-background-color, var(--ev-surface));
    font-size: 12px; font-weight: 600;
    white-space: nowrap;
    cursor: pointer;
    transition: background .4s ease, transform .15s ease;
    animation: chip-in .45s cubic-bezier(.2, .8, .2, 1) both;
  }
  .chip:active { transform: scale(.96); }
  .chip svg { width: 16px; height: 16px; fill: currentColor; opacity: .75; flex: none; }
  .chip .muted { font-weight: 500; opacity: .6; }
  .chip.warn { background: color-mix(in srgb, var(--ev-warn) 18%, var(--ev-surface)); }
  .chip.warn svg { fill: var(--ev-warn); opacity: 1; }
  .chip.active { background: color-mix(in srgb, var(--ev-accent) 24%, var(--ev-surface)); }
  .chip.active svg { fill: var(--ev-accent); opacity: 1; }
  .chip.stale { opacity: .7; }
  .chip.spin svg { animation: spin 1s linear infinite; }

  .unavailable .hero, .unavailable .pill { opacity: .5; }
  .debug { font: 11px/1.35 ui-monospace, Menlo, monospace; padding: 4px 6px 8px; user-select: text; -webkit-user-select: text; overflow-x: auto; }
  .debug table { border-collapse: collapse; width: 100%; }
  .debug td { padding: 2px 8px 2px 0; white-space: nowrap; vertical-align: top; }
  .debug td.eid { opacity: .5; }
  .debug tr.unk td { opacity: .55; }
  .debug tr.miss td { color: var(--ev-warn); opacity: .8; }
  .dbg-head { opacity: .6; margin-bottom: 4px; }

  /* battery bar: target marker, estimate sign, held state */
  .limit.target { width: 3px; background: var(--ev-accent); }
  .limit.target.show { opacity: .95; }
  .state-charging .limit.target.show { animation: none; }
  .approx { display: none; font-weight: 600; opacity: .6; margin-right: 1px; }
  .approx.show { display: inline; }
  .state-held .dot { background: var(--ev-accent); }

  /* charge target slider: the Bubble slider again, with Confirm / Cancel beside it */
  .tgt { display: flex; align-items: center; gap: 6px; }
  .tgt.hidden { display: none; }
  .tgt-track {
    position: relative;
    display: flex; align-items: center;
    flex: 1 1 auto; min-width: 0;
    height: 50px;
    border-radius: 25px;
    background: var(--ev-surface);
    overflow: hidden;
    cursor: grab;
    touch-action: pan-y;
    outline: none;
  }
  .tgt-track:focus-visible { box-shadow: 0 0 0 2px var(--ev-accent); }
  .tgt-track.dragging { cursor: grabbing; }
  .tgt-fill {
    position: absolute; inset: 0 auto 0 0;
    width: 50px;
    background: color-mix(in srgb, var(--ev-accent) 26%, transparent);
    border-radius: 0 25px 25px 0;
    transition: width .35s cubic-bezier(.2, .8, .2, 1), background .3s ease;
  }
  .tgt-track.dragging .tgt-fill { transition: background .3s ease; }
  .tgt.trip .tgt-fill { background: color-mix(in srgb, var(--ev-accent) 40%, transparent); }
  .tgt.pending .tgt-fill {
    background: linear-gradient(90deg,
      color-mix(in srgb, var(--ev-accent) 42%, transparent),
      color-mix(in srgb, var(--ev-accent) 78%, transparent));
  }
  .tgt-daily {
    position: absolute; top: 14px; bottom: 14px; width: 2px; margin-left: -1px;
    border-radius: 1px;
    background: var(--ev-text);
    opacity: 0;
    transition: opacity .3s ease;
  }
  .tgt-daily.show { opacity: .28; }
  .tgt-soc {
    position: absolute; bottom: 5px; width: 6px; height: 6px; margin-left: -3px;
    border-radius: 50%;
    background: var(--ev-text);
    opacity: 0;
    transition: left .8s ease, opacity .3s ease;
  }
  .tgt-soc.show { opacity: .32; }
  .tgt-icon {
    position: relative; z-index: 1;
    display: flex; align-items: center; justify-content: center;
    width: 38px; height: 38px; margin: 6px; flex: none;
    border-radius: 50%;
    background: var(--ev-surface);
    pointer-events: none;
  }
  .tgt-icon svg { width: 20px; height: 20px; fill: var(--ev-accent); }
  .tgt-text {
    position: relative; z-index: 1;
    display: flex; flex-direction: column; justify-content: center;
    min-width: 0;
    margin-inline: 4px 12px;
    line-height: 18px;
    pointer-events: none;
  }
  .tgt-val { font-size: 15px; font-weight: 700; font-variant-numeric: tabular-nums; }
  .tgt-sub { font-size: 12px; opacity: .72; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .tgt-btn {
    display: none; align-items: center; justify-content: center; flex: none;
    width: 50px; height: 50px; padding: 0;
    border: 0; border-radius: 50%;
    background: var(--ev-surface);
    color: var(--ev-text);
    cursor: pointer;
    transition: transform .15s ease, opacity .3s ease;
    animation: chip-in .3s cubic-bezier(.2, .8, .2, 1) both;
  }
  .tgt-btn svg { width: 22px; height: 22px; fill: currentColor; }
  .tgt-btn:active { transform: scale(.94); }
  .tgt-btn:focus-visible { outline: 2px solid var(--ev-accent); outline-offset: 2px; }
  .tgt-btn.confirm { background: var(--ev-accent); color: #fff; }
  .tgt-btn.cancel svg, .tgt-btn.daily svg { opacity: .75; }
  .tgt.pending .tgt-btn.confirm, .tgt.pending .tgt-btn.cancel { display: flex; }
  .tgt.trip .tgt-btn.daily { display: flex; }
  .tgt.sending .tgt-btn.confirm { animation: level-pulse 1s ease-in-out infinite; }
  .tgt.off .tgt-track { opacity: .5; cursor: default; }

  @keyframes ping { 0% { transform: scale(.6); opacity: .9; } 100% { transform: scale(2.2); opacity: 0; } }
  @keyframes breathe { 0%, 100% { opacity: .55; transform: scaleX(.94); } 50% { opacity: .95; transform: scaleX(1.02); } }
  @keyframes sweep { from { background-position: 120% 0; } to { background-position: -120% 0; } }
  @keyframes limit-flash { 0%, 100% { opacity: .4; } 50% { opacity: .1; } }
  @keyframes halo {
    0% { box-shadow: 0 0 0 0 color-mix(in srgb, var(--ev-accent) 55%, transparent); }
    100% { box-shadow: 0 0 0 9px color-mix(in srgb, var(--ev-accent) 0%, transparent); }
  }
  @keyframes level-pulse { 0%, 100% { opacity: 1; } 50% { opacity: .55; } }
  @keyframes chip-in { from { opacity: 0; transform: translateX(8px); } to { opacity: 1; transform: none; } }
  @keyframes spin { to { transform: rotate(360deg); } }
  @keyframes lamp-on { 0% { opacity: 0; } 12% { opacity: .9; } 18% { opacity: .15; } 30% { opacity: 1; } 100% { opacity: 1; } }

  @media (prefers-reduced-motion: reduce) {
    *, *::before, *::after { animation: none !important; transition: none !important; }
  }
`;

const icon = (name) => `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${ICONS[name] || ''}"/></svg>`;
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const BAD = new Set(['unavailable', 'unknown', 'none', '']);
const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));

class EvseChargeCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: 'open' });
    this._vals = {};
    this._raf = {};
    this._sig = null;
    this._chipSig = null;
    this._pending = null; // slider value not yet confirmed
    this._dragging = false;
  }

  static getStubConfig() { return {}; }

  static getConfigForm() {
    const labels = {
      device: 'Car',
      name: 'Name',
      chips: 'Buttons',
      slider: 'Show the charge target slider (charging control only)',
      slider_step: 'Slider step',
      show_ok: 'Show buttons that have nothing to report',
      aux_battery_warning: 'Warn when 12V battery is below',
      accent_color: 'Accent color',
      lights: 'Headlights & taillights',
      limit_bars: 'Charge limit bars',
      image: 'Car image',
      car_position: 'Car position',
      headlight_position: 'Headlight position',
      taillight_position: 'Taillight position',
      charge_port_position: 'Charge port position',
      prefix: 'Entity prefix',
      debug: 'Show entity debug table',
      ...ENTITY_LABELS,
    };
    const helpers = {
      device: 'Leave empty to use the first one found.',
      chips: 'Leave all unticked to show every button. Drag to reorder. "Alerts" and "Climate" only appear when there is something to show.',
      slider_step: 'Drag in steps of this many percent. The daily limit can always be picked exactly.',
      show_ok: 'Also show "All closed", "Tires OK" and an empty Health button.',
      aux_battery_warning: 'Percent from the cloud, or 12.0 V from OBD-II.',
      limit_bars: "Solid bar for the car's own limit, dashed bar for DC. They flash while charging.",
      accent_color: 'Any CSS color, e.g. #e8964a or var(--blue-color).',
      image: 'URL of a transparent side view, e.g. /local/ioniq5.webp. Leave empty for the built-in drawing.',
      headlight_position: 'Only with your own image: "x% y% [width%]"; separate several lamps with commas.',
      taillight_position: 'Only with your own image: "x% y% [width%]".',
      charge_port_position: '"x% y%" on the image.',
      prefix: 'Only if Hyundai / Kia entities are not found, e.g. ioniq_5 for sensor.ioniq_5_ev_battery_level.',
    };
    const text = (name) => ({ name, selector: { text: {} } });
    const bool = (name) => ({ name, selector: { boolean: {} } });
    return {
      schema: [
        { name: 'device', selector: { device: { integration: DOMAIN } } },
        text('name'),
        bool('slider'),
        { name: 'slider_step', selector: { number: { min: 1, max: 10, mode: 'box', unit_of_measurement: '%' } } },
        { name: 'chips', selector: { select: { multiple: true, reorder: true, mode: 'list',
          options: DEFAULT_CHIPS.map((value) => ({ value, label: CHIP_LABELS[value] })) } } },
        bool('show_ok'),
        { name: 'aux_battery_warning', selector: { number: { min: 0, max: 100, mode: 'box', unit_of_measurement: '%' } } },
        { type: 'expandable', name: '', title: 'Appearance', flatten: true, schema: [
          text('accent_color'),
          { name: 'lights', selector: { select: { mode: 'dropdown', options: [
            { value: 'auto', label: 'On in dark mode' }, { value: 'on', label: 'Always on' }, { value: 'off', label: 'Off' }] } } },
          { name: 'limit_bars', selector: { select: { mode: 'dropdown', options: [
            { value: 'always', label: 'Always' }, { value: 'charging', label: 'Only when charging' },
            { value: 'ac', label: 'Only the car limit' }, { value: 'dc', label: 'Only DC' }] } } },
          text('image'),
          { name: 'car_position', selector: { select: { mode: 'dropdown', options: [
            { value: 'right', label: 'Right (text on the left)' }, { value: 'left', label: 'Left (text on the right)' }] } } },
          text('headlight_position'),
          text('taillight_position'),
          text('charge_port_position'),
        ] },
        { type: 'expandable', name: 'entities', title: 'Hyundai / Kia entities', schema:
          Object.entries(SLOTS).map(([name, [domain]]) => ({ name, selector: { entity: { domain } } })) },
        { type: 'expandable', name: '', title: 'Advanced', flatten: true, schema: [text('prefix'), bool('debug')] },
      ],
      computeLabel: (s) => labels[s.name] || s.name,
      computeHelper: (s) => helpers[s.name],
      assertConfig: (config) => {
        if (config.chips != null && !Array.isArray(config.chips)) {
          throw new Error('chips is a comma-separated string; write it as a list to use the visual editor');
        }
      },
    };
  }

  setConfig(config) {
    this._config = { aux_battery_warning: 60, slider_step: 5, ...(config || {}) };
    this._map = null;
    this._sig = null;
    this._chipSig = null;
    if (this.shadowRoot.firstChild) this._build();
    if (this._hass) this.hass = this._hass;
  }

  getCardSize() { return 5; }
  getGridOptions() { return { columns: 12, min_columns: 6, rows: 'auto' }; }

  connectedCallback() {
    this._tick = setInterval(() => { this._chipSig = null; this._sig = null; if (this._hass) this.hass = this._hass; }, 60000);
  }
  disconnectedCallback() { clearInterval(this._tick); clearTimeout(this._pendingTimer); if (this._ro) this._ro.disconnect(); }

  /* where the headlamp sits inside the hero, so the beam can start there */
  _placeBeam() {
    const hero = this.shadowRoot.querySelector('.hero');
    const lamp = this.shadowRoot.querySelector('.lamp-head path:nth-child(3), .lamp-dot.head');
    if (!hero || !lamp) return;
    const h = hero.getBoundingClientRect();
    const l = lamp.getBoundingClientRect();
    if (!h.width || !l.width) return;
    const facingRight = this._config.car_position === 'left';
    const x = l.left + l.width * (facingRight ? .75 : .25) - h.left + (facingRight ? 0 : 8);
    const y = l.top + l.height / 2 - h.top + 8;
    hero.style.setProperty('--hx', `${x.toFixed(1)}px`);
    hero.style.setProperty('--hy', `${y.toFixed(1)}px`);
  }

  /* ---------- entity discovery ---------- */

  _discover(hass) {
    const cfg = this._config;
    const all = hass.entities ? Object.values(hass.entities) : [];
    const map = {};

    // 1. The charge manager's own device.
    //    `device` may also be the Hyundai / Kia car itself, as in HMG Card's configuration.
    const mine = all.filter((e) => e.platform === DOMAIN);
    const cars = mine.filter((e) => e.translation_key === 'status' && e.entity_id.startsWith('sensor.'));
    const kiaOf = (e) => ((hass.states[e.entity_id] || {}).attributes || {}).vehicle_devices;
    const car = cfg.device
      ? cars.find((e) => e.device_id === cfg.device) || cars.find((e) => (kiaOf(e) || {}).kia_uvo === cfg.device)
      : cars[0];
    const mgrDevice = car && car.device_id;
    // Until every car has reported its devices, `device` may still turn out to match one.
    this._unsettled = !!cfg.device && !car && cars.some((e) => !kiaOf(e));
    for (const e of mine) {
      if (!mgrDevice || e.device_id !== mgrDevice) continue;
      for (const [slot, [dom, tk]] of Object.entries(MGR)) {
        if (e.translation_key === tk && e.entity_id.startsWith(`${dom}.`)) map[`mgr_${slot}`] = e.entity_id;
      }
    }
    this._mgrDevice = mgrDevice;
    const status = map.mgr_status && hass.states[map.mgr_status];
    const attrs = (status && status.attributes) || {};

    // 2. OBD-II and charger entities, as the integration resolved them.
    const obd = (attrs.vehicle_entities && attrs.vehicle_entities.obd_ble) || {};
    for (const slot of OBD_SLOTS) if (obd[slot]) map[`obd_${slot}`] = obd[slot];
    const ch = attrs.charger_entities || {};
    for (const slot of CHARGER_SLOTS) if (ch[slot]) map[`charger_${slot}`] = ch[slot];

    // 3. Hyundai / Kia entities: the car's own, or else the first car found (never a mix of two).
    const kia = all.filter((e) => e.platform === 'kia_uvo');
    let kiaDevice = attrs.vehicle_devices && attrs.vehicle_devices.kia_uvo;
    if (!kiaDevice && !car && cfg.device) kiaDevice = cfg.device;
    if (!kiaDevice) {
      const first = kia.find((e) => e.translation_key === 'ev_battery_percentage' && e.entity_id.startsWith('sensor.'));
      kiaDevice = first && first.device_id;
    }
    const regs = kiaDevice ? kia.filter((e) => e.device_id === kiaDevice) : kia;
    const byKey = {};
    for (const e of regs) if (e.translation_key) byKey[`${e.entity_id.split('.')[0]}:${e.translation_key}`] = e.entity_id;
    let prefix = cfg.prefix;
    if (!prefix && (regs.length || !car)) {
      const bid = byKey['sensor:ev_battery_percentage'] ||
        (!car && Object.keys(hass.states).find((id) => /^sensor\..+_ev_battery_level$/.test(id)));
      if (bid) prefix = bid.split('.')[1].replace(/_ev_battery_level$/, '');
    }
    for (const [slot, [dom, tk, suffix]] of Object.entries(SLOTS)) {
      const guess = prefix ? `${dom}.${prefix}_${suffix}` : null;
      map[slot] = (cfg.entities && cfg.entities[slot]) || byKey[`${dom}:${tk}`] ||
        (guess && hass.states[guess] ? guess : null);
    }
    this._kiaDevice = kiaDevice || (map.battery && hass.entities && hass.entities[map.battery] ? hass.entities[map.battery].device_id : null);

    const devName = (id) => { const d = id && hass.devices ? hass.devices[id] : null; return d ? (d.name_by_user || d.name) : null; };
    this._deviceName = devName(this._kiaDevice) || devName(mgrDevice);
    this._attrSig = JSON.stringify([attrs.vehicle_devices, attrs.vehicle_entities, attrs.charger_entities]);
    this._map = map;
  }

  /* ---------- state helpers ---------- */

  _s(slot) { const id = this._map[slot]; return id ? this._hass.states[id] : undefined; }
  _ok(s) { return !!s && !BAD.has(String(s.state).toLowerCase()); }
  _num(slot) { const s = this._s(slot); if (!this._ok(s)) return null; const n = parseFloat(s.state); return Number.isFinite(n) ? n : null; }
  _on(slot) { const s = this._s(slot); return this._ok(s) ? s.state === 'on' : null; }
  _unit(slot) { const s = this._s(slot); return (s && s.attributes.unit_of_measurement) || ''; }
  _attrs() { const s = this._s('mgr_status'); return (s && s.attributes) || {}; }
  _lang() { return (this._hass.locale && this._hass.locale.language) || this._hass.language || navigator.language; }
  _fmt(n, digits = 0) { return new Intl.NumberFormat(this._lang(), { maximumFractionDigits: digits }).format(n); }

  _minutes(slot) {
    const n = this._num(slot);
    if (n == null) return null;
    const u = this._unit(slot);
    if (u === 'h') return n * 60;
    if (u === 's') return n / 60;
    if (u === 'd') return n * 1440;
    return n;
  }
  _dur(min) {
    const m = Math.max(0, Math.round(min));
    const h = Math.floor(m / 60);
    return h ? `${h}h ${String(m % 60).padStart(2, '0')}m` : `${m}m`;
  }
  _ago(iso) {
    const t = Date.parse(iso);
    if (!Number.isFinite(t)) return null;
    const m = Math.round((Date.now() - t) / 60000);
    if (m < 1) return { text: 'now', min: 0 };
    if (m < 60) return { text: `${m}m ago`, min: m };
    if (m < 1440) return { text: `${Math.round(m / 60)}h ago`, min: m };
    return { text: `${Math.round(m / 1440)}d ago`, min: m };
  }

  /* ---------- DOM ---------- */

  _build() {
    const c = this._config;
    const img = c.image
      ? `<img src="${esc(c.image)}" alt="" draggable="false">`
      : CAR_SVG;
    const pairs = (v) => String(v || '').split(',').map((x) => x.trim().split(/\s+/)).filter((x) => x.length >= 2);
    const lampDot = (k, [x, y, w]) =>
      `<div class="lamp lamp-dot ${k} ${parseFloat(x) > 50 ? 'to-right' : 'to-left'}" ` +
      `style="left:${esc(x)};top:${esc(y)}${w ? `;--w:${esc(w)}` : ''}">${k === 'head' ? '<i class="beam"></i>' : ''}</div>`;
    const lampDots = !c.image ? '' :
      pairs(c.headlight_position).map((p) => lampDot('head', p)).join('') +
      pairs(c.taillight_position).map((p) => lampDot('tail', p)).join('');
    const port = (c.charge_port_position || (c.image ? '' : '88% 54%')).split(/\s+/);
    this.shadowRoot.innerHTML = `
      <style>${STYLES}</style>
      <ha-card class="card${c.car_position === 'left' ? ' car-left' : ''}">
        <div class="hero" data-act="hero">
          <div class="hero-beam"><i></i></div>
          <div class="hero-text">
            <div class="name"></div>
            <div class="status"><span class="dot"></span><span class="status-text"></span></div>
            <div class="range"><span class="range-val">–</span><span class="range-unit"></span></div>
          </div>
          <div class="car-wrap">
            <div class="glow"></div>
            <div class="car"><div class="car-box${c.image ? ' has-img' : ''}">${img}
              ${port.length === 2 ? `<div class="port" style="left:${esc(port[0])};top:${esc(port[1])}"></div>` : ''}
              ${lampDots}
            </div></div>
          </div>
        </div>
        <div class="pill" data-act="battery">
          <div class="fill"><div class="shimmer"></div></div>
          <div class="limit ac"></div>
          <div class="limit dc"></div>
          <div class="limit target"></div>
          <div class="icon-wrap">
            <svg class="bat" viewBox="0 0 24 24">
              <rect class="cap" x="9" y="1.6" width="6" height="2.4" rx="1"/>
              <rect class="shell" x="5.8" y="3.8" width="12.4" height="18.4" rx="3"/>
              <rect class="level" x="8" y="20" width="8" height="0" rx="1.4"/>
              <path class="bolt" d="M12.9 7.2 L9 13.4 H11.6 L10.9 18.6 L15 12 H12.3 Z" stroke="var(--ev-surface)" stroke-width="1.1" stroke-linejoin="round"/>
            </svg>
          </div>
          <div class="pill-text">
            <div class="pct"><span class="approx">≈</span><span class="pct-val">–</span><small>%</small></div>
            <div class="sub"></div>
          </div>
          <div class="pill-right"><b class="eta"></b><span class="eta-label"></span></div>
        </div>
        <div class="chips-scroll"><div class="chips"></div></div>
        ${c.slider === false ? '' : `
        <div class="tgt">
          <div class="tgt-track" role="slider" tabindex="0" aria-label="Charge target" aria-valuemin="0" aria-valuemax="100">
            <div class="tgt-fill"></div>
            <div class="tgt-soc"></div>
            <div class="tgt-daily"></div>
            <div class="tgt-icon">${icon('batteryCharging')}</div>
            <div class="tgt-text"><b class="tgt-val">–</b><span class="tgt-sub"></span></div>
          </div>
          <button class="tgt-btn cancel" data-act="cancel" aria-label="Cancel">${icon('close')}</button>
          <button class="tgt-btn confirm" data-act="confirm" aria-label="Confirm">${icon('check')}</button>
          <button class="tgt-btn daily" data-act="daily" aria-label="Back to daily limit">${icon('restore')}</button>
        </div>`}
        ${c.debug ? '<div class="debug"></div>' : ''}
      </ha-card>`;
    const $ = (s) => this.shadowRoot.querySelector(s);
    this._el = {
      card: $('.card'), name: $('.name'), range: $('.range-val'), rangeUnit: $('.range-unit'),
      status: $('.status-text'), fill: $('.fill'), limitAc: $('.limit.ac'), limitDc: $('.limit.dc'),
      limitTarget: $('.limit.target'), level: $('.level'), approx: $('.approx'),
      pct: $('.pct-val'), sub: $('.sub'), right: $('.pill-right'), eta: $('.eta'), etaLabel: $('.eta-label'),
      chips: $('.chips'), chipsScroll: $('.chips-scroll'), debug: $('.debug'),
      tgt: $('.tgt'), track: $('.tgt-track'), tFill: $('.tgt-fill'), tSoc: $('.tgt-soc'), tDaily: $('.tgt-daily'),
      tVal: $('.tgt-val'), tSub: $('.tgt-sub'),
    };
    if (c.accent_color) this.style.setProperty('--ev-accent', c.accent_color);
    else this.style.removeProperty('--ev-accent');

    this.shadowRoot.addEventListener('click', (ev) => {
      const t = ev.composedPath().find((n) => n.dataset && n.dataset.act);
      if (!t) return;
      const act = t.dataset.act;
      if (act === 'refresh') return this._refresh(t);
      if (act === 'hero') return this._moreInfo(this._map.location || this._map.mgr_status);
      if (act === 'battery') return this._moreInfo(this._map.mgr_soc || this._map.battery);
      if (act === 'entity') return this._moreInfo(t.dataset.entity);
      if (act === 'confirm') return this._confirm();
      if (act === 'cancel') return this._setPending(null);
      if (act === 'daily') return this._resetDaily();
    });
    if (this._el.track) this._bindSlider(this._el.track);
    this._vals = {};
    if (this._ro) this._ro.disconnect();
    if (window.ResizeObserver) {
      this._ro = new ResizeObserver(() => this._placeBeam());
      this._ro.observe(this.shadowRoot.querySelector('.hero'));
    }
    requestAnimationFrame(() => this._placeBeam());
  }

  _moreInfo(entityId) {
    if (!entityId) return;
    this.dispatchEvent(new CustomEvent('hass-more-info', { detail: { entityId }, bubbles: true, composed: true }));
  }

  _haptic(kind = 'light') {
    this.dispatchEvent(new CustomEvent('haptic', { detail: kind, bubbles: true, composed: true }));
  }

  _toast(message) {
    this.dispatchEvent(new CustomEvent('hass-notification', { detail: { message }, bubbles: true, composed: true }));
  }

  _refresh(chip) {
    if (!this._hass || !this._kiaDevice) return this._moreInfo(this._map.updated);
    this._haptic();
    chip.classList.add('spin');
    // `update` pulls Hyundai's cached status; it does not wake the car (force_update would).
    this._hass.callService('kia_uvo', 'update', { device_id: this._kiaDevice })
      .catch(() => {})
      .finally(() => setTimeout(() => chip.classList.remove('spin'), 900));
  }

  _tween(key, el, to, digits = 0) {
    const reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (to == null) { el.textContent = '–'; this._vals[key] = null; return; }
    const from = this._vals[key];
    this._vals[key] = to;
    cancelAnimationFrame(this._raf[key]);
    if (reduce || from === to) { el.textContent = this._fmt(to, digits); return; }
    const start = from == null ? 0 : from;
    const t0 = performance.now();
    const d = from == null ? 1100 : 800;
    const step = (t) => {
      const p = Math.min(1, (t - t0) / d);
      const e = 1 - Math.pow(1 - p, 3);
      el.textContent = this._fmt(start + (to - start) * e, digits);
      if (p < 1) this._raf[key] = requestAnimationFrame(step);
    };
    this._raf[key] = requestAnimationFrame(step);
  }

  /* ---------- the target slider ---------- */

  _range() {
    const a = this._attrs();
    const lo = Number.isFinite(a.min_target) ? a.min_target : 20;
    const hi = Number.isFinite(a.car_limit) ? a.car_limit : 100;
    return [lo, Math.max(lo + 1, hi)];
  }

  _valueAt(clientX) {
    const r = this._el.track.getBoundingClientRect();
    const [lo, hi] = this._range();
    const f = clamp((clientX - r.left - 50) / Math.max(1, r.width - 50), 0, 1);
    const raw = lo + f * (hi - lo);
    const step = Math.max(1, Number(this._config.slider_step) || 5);
    const daily = this._attrs().daily_limit;
    let v = Math.round(raw / step) * step;
    if (Number.isFinite(daily) && Math.abs(raw - daily) <= step / 2) v = daily;
    return clamp(v, lo, hi);
  }

  _bindSlider(track) {
    const enabled = () => this._attrs().target != null && this._s('mgr_managed') && this._s('mgr_managed').state !== 'off';
    track.addEventListener('pointerdown', (ev) => {
      if (!enabled() || ev.button > 0) return;
      this._dragging = true;
      this._dragStart = ev.clientX;
      track.setPointerCapture(ev.pointerId);
      track.classList.add('dragging');
    });
    track.addEventListener('pointermove', (ev) => {
      if (!this._dragging) return;
      if (Math.abs(ev.clientX - this._dragStart) < 4 && this._pending == null) return; // a tap, not a drag yet
      const v = this._valueAt(ev.clientX);
      if (v !== this._pending) { this._pending = v; this._haptic('selection'); this._renderSlider(); }
    });
    const end = (ev) => {
      if (!this._dragging) return;
      this._dragging = false;
      track.classList.remove('dragging');
      if (ev.type === 'pointerup') this._setPending(this._valueAt(ev.clientX));
      else this._renderSlider();
    };
    track.addEventListener('pointerup', end);
    track.addEventListener('pointercancel', end);
    track.addEventListener('keydown', (ev) => {
      if (!enabled()) return;
      const step = Math.max(1, Number(this._config.slider_step) || 5);
      const [lo, hi] = this._range();
      const cur = this._pending ?? this._attrs().target;
      if (['ArrowRight', 'ArrowUp'].includes(ev.key)) this._setPending(clamp(cur + step, lo, hi));
      else if (['ArrowLeft', 'ArrowDown'].includes(ev.key)) this._setPending(clamp(cur - step, lo, hi));
      else if (ev.key === 'Enter') this._confirm();
      else if (ev.key === 'Escape') this._setPending(null);
      else return;
      ev.preventDefault();
    });
  }

  _setPending(v) {
    clearTimeout(this._pendingTimer);
    const target = this._attrs().target;
    this._pending = v == null || v === target ? null : v;
    // Forget an unconfirmed change after a minute.
    if (this._pending != null) this._pendingTimer = setTimeout(() => this._setPending(null), 60000);
    this._renderSlider();
  }

  _confirm() {
    if (this._pending == null || !this._hass) return;
    const target = this._pending;
    this._haptic('success');
    this._el.tgt.classList.add('sending');
    this._hass.callService(DOMAIN, 'set_charge_target', { target, ...(this._mgrDevice ? { device_id: this._mgrDevice } : {}) })
      .then(() => { this._pending = null; })
      .catch((err) => { this._haptic('failure'); this._toast(`Couldn't set the charge target: ${err.message || err}`); })
      .finally(() => { this._el.tgt.classList.remove('sending'); clearTimeout(this._pendingTimer); this._renderSlider(); });
  }

  _resetDaily() {
    if (!this._hass) return;
    this._haptic();
    this._hass.callService(DOMAIN, 'reset_charge_target', this._mgrDevice ? { device_id: this._mgrDevice } : {})
      .catch((err) => this._toast(`Couldn't go back to the daily limit: ${err.message || err}`));
  }

  _renderSlider() {
    const el = this._el;
    if (!el.tgt) return;
    const a = this._attrs();
    const managed = this._s('mgr_managed');
    const off = !managed || managed.state === 'off';
    const has = a.target != null;
    el.tgt.classList.toggle('hidden', !has);
    if (!has) return;
    const [lo, hi] = this._range();
    const frac = (v) => clamp((v - lo) / (hi - lo), 0, 1);
    const track = (f) => `calc(50px + (100% - 50px) * ${f})`;
    const pending = this._pending;
    const shown = pending ?? a.target;
    const daily = a.daily_limit;
    const trip = !!a.trip_active;

    el.tFill.style.width = track(frac(shown));
    el.tDaily.style.left = track(frac(daily));
    el.tDaily.classList.toggle('show', Number.isFinite(daily) && daily > lo && daily < hi);
    const soc = this._num('mgr_soc');
    el.tSoc.classList.toggle('show', soc != null && soc >= lo && soc <= hi);
    if (soc != null) el.tSoc.style.left = track(frac(soc));
    el.track.setAttribute('aria-valuenow', String(shown));
    el.track.setAttribute('aria-valuemin', String(lo));
    el.track.setAttribute('aria-valuemax', String(hi));
    el.tVal.textContent = `${this._fmt(shown)}%`;

    let sub;
    if (off) sub = 'Charge management off';
    else if (pending != null) sub = pending === daily ? 'Back to the daily limit?' : (pending >= hi ? 'Charge to the car limit?' : 'Charge to this level?');
    else if (trip) sub = `Trip · then back to ${this._fmt(daily)}%`;
    else if (a.target >= hi) sub = "Car's own limit";
    else sub = 'Daily limit';
    el.tSub.textContent = sub;
    el.tgt.classList.toggle('pending', pending != null);
    el.tgt.classList.toggle('trip', trip && pending == null);
    el.tgt.classList.toggle('off', off);
  }

  /* ---------- update ---------- */

  set hass(hass) {
    this._hass = hass;
    if (!this._config) return;
    if (!this._el) this._build();
    const count = Object.keys(hass.entities || hass.states).length;
    const statusAttrs = this._map && this._map.mgr_status && hass.states[this._map.mgr_status]
      ? hass.states[this._map.mgr_status].attributes : null;
    const attrSig = statusAttrs ? JSON.stringify([statusAttrs.vehicle_devices, statusAttrs.vehicle_entities, statusAttrs.charger_entities]) : null;
    if (!this._map || this._unsettled || this._entCount !== count || (attrSig && attrSig !== this._attrSig)) {
      this._entCount = count;
      this._discover(hass);
    }
    const ids = Object.values(this._map).filter(Boolean);
    const sig = ids.map((id) => hass.states[id]).concat(hass.locale, hass.themes && hass.themes.darkMode);
    if (this._sig && sig.length === this._sig.length && sig.every((s, i) => s === this._sig[i])) return;
    this._sig = sig;
    this._render();
  }

  _render() {
    const el = this._el;
    const cfg = this._config;
    const a = this._attrs();
    const mstatus = this._ok(this._s('mgr_status')) ? this._s('mgr_status').state : null;
    const soc = this._num('mgr_soc') ?? this._num('battery');
    const range = this._num('range') ?? this._num('total_range');
    const chargerState = a.charger_state;
    const charging = a.charging === true || chargerState === 'charging' || this._on('charging') === true;
    const plugged = a.plugged === true || (a.plugged == null && this._on('plugged') === true) || charging;
    const ready = this._on('engine') === true;
    const climate = this._on('climate_on') === true;
    const power = a.power_kw ?? this._num('charge_power');
    const isDc = power != null && power > 25;
    const target = a.target;
    const carLimit = a.car_limit ?? this._num('limit_ac');
    const goal = target != null ? Math.min(target, carLimit ?? 100) : (this._num(isDc ? 'limit_dc' : 'limit_ac') ?? this._num('limit_ac'));
    const completion = a.estimated_completion ? Date.parse(a.estimated_completion) : NaN;
    const left = Number.isFinite(completion) ? (completion - Date.now()) / 60000 : this._minutes('charge_time');

    let state = 'parked';
    if (charging) state = 'charging';
    else if (ready) state = 'ready';
    else if (climate) state = 'climate';
    else if (mstatus === 'holding') state = 'held';
    else if (plugged) state = 'plugged';

    const card = el.card;
    card.className = `card state-${state}` + (cfg.car_position === 'left' ? ' car-left' : '') + (plugged ? ' plugged' : '') + (this._isDark() ? ' dark' : '') +
      (soc != null && soc <= 20 ? ' low' : '') +
      (soc == null && range == null ? ' unavailable' : '');

    el.name.textContent = cfg.name || this._deviceName || 'EV';
    // Range when the car reports it; otherwise the charge level.
    if (range != null) {
      this._tween('range', el.range, range);
      el.rangeUnit.textContent = this._unit('range') || this._unit('total_range') || 'mi';
    } else {
      this._tween('range', el.range, soc);
      el.rangeUnit.textContent = soc != null ? '%' : '';
    }

    /* status line */
    let status;
    if (state === 'charging') {
      status = power != null && power > 0 ? `${isDc ? 'Fast charging' : 'Charging'} · ${this._fmt(power, 1)} kW` : 'Charging';
    } else if (state === 'ready') status = 'Ready';
    else if (state === 'climate') {
      const t = this._num('set_temp');
      status = t != null ? `Climate on · ${this._fmt(t)}°` : 'Climate on';
    } else if (state === 'held') {
      status = `Held at ${this._fmt(target)}%`;
    } else if (state === 'plugged') {
      if (mstatus === 'fault') status = 'Charger fault';
      else if (mstatus === 'charger_offline') status = 'Charger offline';
      else if (mstatus === 'complete' || (goal != null && soc != null && soc >= goal)) status = 'Charge complete';
      else if (mstatus === 'no_data') status = 'Plugged in · no battery data';
      else status = 'Plugged in';
    } else {
      const where = this._where();
      status = where ? `Parked · ${where}` : 'Parked';
    }
    if (soc == null && range == null) status = 'Waiting for car data…';
    el.status.textContent = status;

    /* battery pill */
    const pct = soc == null ? 0 : clamp(soc, 0, 100);
    const track = (p) => `calc(50px + (100% - 50px) * ${p / 100})`;
    requestAnimationFrame(() => { el.fill.style.width = track(pct); });
    // limit_bars: always | charging | ac | dc ('ac' = the car's own limit)
    const bars = cfg.limit_bars || 'always';
    const showBars = bars !== 'charging' || charging;
    const placeBar = (node, value, wanted) => {
      const on = wanted && showBars && value != null;
      node.classList.toggle('show', on);
      if (value != null) node.style.left = track(clamp(value, 0, 100));
    };
    placeBar(el.limitAc, carLimit, bars !== 'dc');
    placeBar(el.limitDc, this._num('limit_dc'), bars !== 'ac');
    placeBar(el.limitTarget, target != null && carLimit != null && target < carLimit ? target : null, true);
    const h = 15.4 * pct / 100;
    el.level.setAttribute('height', h.toFixed(2));
    el.level.setAttribute('y', (20.6 - h).toFixed(2));
    this._tween('soc', el.pct, soc);
    el.approx.classList.toggle('show', a.soc_estimated === true);

    let sub = '';
    if (charging) {
      if (goal != null && left != null && left > 0) {
        const opts = { hour: 'numeric', minute: '2-digit' };
        if (left >= 1440) Object.assign(opts, { weekday: 'short', month: 'short', day: 'numeric' });
        const eta = new Date(Date.now() + left * 60000).toLocaleString(this._lang(), opts);
        sub = `To ${this._fmt(goal)}% by ${eta} · ${this._dur(left)} left`;
      } else if (goal != null) sub = `Charging to ${this._fmt(goal)}%`;
      else sub = 'Charging';
    } else if (state === 'held') {
      sub = a.trip_active ? 'Trip target reached' : 'Daily limit reached';
    } else if (plugged) {
      sub = goal != null ? `Plugged in · ${target != null ? 'target' : 'limit'} ${this._fmt(goal)}%` : 'Plugged in';
    } else if (target != null) {
      sub = a.trip_active ? `Trip target ${this._fmt(target)}%` : `Charges to ${this._fmt(target)}%`;
    } else if (goal != null) {
      sub = `Charge limit ${this._fmt(goal)}%`;
    } else if (soc && range) {
      sub = `≈ ${this._fmt(range / soc * 100)} ${el.rangeUnit.textContent} at 100%`;
    } else sub = 'Battery';
    el.sub.textContent = sub;

    // The time left is in the subtitle: a right-hand column would sit on top of the limit bars.
    el.right.classList.remove('has');

    if (!this._dragging) this._renderSlider();
    this._renderChips({ plugged, a, mstatus });
  }

  _isDark() {
    const mode = this._config.lights || 'auto';
    if (mode === 'on') return true;
    if (mode === 'off') return false;
    const t = this._hass && this._hass.themes;
    if (t && typeof t.darkMode === 'boolean') return t.darkMode;
    return !!(window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches);
  }

  _where() {
    const loc = this._s('location');
    const geo = this._s('geocode');
    if (this._ok(loc)) {
      if (loc.state === 'home') return 'Home';
      if (loc.state !== 'not_home') {
        const zone = this._hass.states[`zone.${loc.state}`];
        return (zone && zone.attributes.friendly_name) || loc.state.replace(/_/g, ' ').replace(/^\w/, (c) => c.toUpperCase());
      }
    }
    if (this._ok(geo)) return String(geo.state).split(',')[0];
    return this._ok(loc) ? 'Away' : null;
  }

  _chipModel({ plugged, a, mstatus }) {
    const chips = [];
    const cfg = this._config;
    const order = Array.isArray(cfg.chips) && cfg.chips.length ? cfg.chips
      : typeof cfg.chips === 'string' ? cfg.chips.split(',').map((s) => s.trim()) : DEFAULT_CHIPS;

    const add = (o) => chips.push(o);
    for (const id of order) {
      switch (id) {
        case 'alerts': {
          const open = Object.keys(OPENINGS).filter((k) => this._on(k) === true);
          if (this._on('charge_port') === true && !plugged) open.push('charge_port');
          if (open.length) {
            const label = open.length === 1
              ? `${open[0] === 'charge_port' ? 'Charge port' : OPENINGS[open[0]]} open`
              : `${open.length} open`;
            add({ icon: open[0] === 'trunk' ? 'carBack' : 'carDoor', text: label, cls: 'warn', entity: this._map[open[0]] });
          }
          if (this._on('tires') === true) add({ icon: 'carTireAlert', text: 'Tire pressure', cls: 'warn', entity: this._map.tires });
          if (cfg.show_ok) {
            const doorKeys = Object.keys(OPENINGS).filter((k) => this._on(k) != null);
            if (!open.length && doorKeys.length) add({ icon: 'carDoor', text: 'All closed', entity: this._map[doorKeys[0]] });
            if (this._on('tires') === false) add({ icon: 'carTireAlert', text: 'Tires OK', entity: this._map.tires });
          }
          if (this._on('smart_key') === true) add({ icon: 'keyAlert', text: 'Key fob battery', cls: 'warn', entity: this._map.smart_key });
          if (this._on('washer') === true) add({ icon: 'wiperWash', text: 'Washer fluid', cls: 'warn', entity: this._map.washer });
          if (this._on('brake_fluid') === true) add({ icon: 'carBrakeAlert', text: 'Brake fluid', cls: 'warn', entity: this._map.brake_fluid });
          break;
        }
        case 'charger': {
          if (!a.charger_state) break;
          const entity = this._map.charger_status || this._map.mgr_charger_state;
          if (a.last_error) { add({ icon: 'alertCircle', text: 'Charger not responding', cls: 'warn', entity: this._map.mgr_status }); break; }
          if (a.charger_state === 'faulted') { add({ icon: 'alertCircle', text: 'Charger fault', cls: 'warn', entity }); break; }
          const kwh = this._num('charger_energy_session');
          if (a.charger_state === 'charging') {
            const p = a.power_kw;
            add({ icon: 'flash', text: p != null ? `${this._fmt(p, 1)} kW${kwh != null ? ` · ${this._fmt(kwh, 1)} kWh` : ''}` : 'Charging',
              cls: 'active', entity: this._map.charger_power || entity });
          } else if (mstatus === 'holding') {
            add({ icon: 'pauseCircleOutline', text: kwh ? `Held · ${this._fmt(kwh, 1)} kWh` : 'Held', cls: 'active', entity: this._map.mgr_held || entity });
          } else if (a.charger_state === 'unplugged') {
            add({ icon: 'evStation', text: CHARGER_TEXT.unplugged, entity });
          } else {
            add({ icon: a.charger_state === 'unavailable' ? 'powerPlugOff' : 'evStation', text: CHARGER_TEXT[a.charger_state] || 'Charger',
              cls: a.charger_state === 'unavailable' ? 'stale' : '', entity });
          }
          break;
        }
        case 'source': {
          if (!a.soc_source) break;
          const ago = a.soc_measured_at ? this._ago(a.soc_measured_at) : null;
          const name = SOURCE_TEXT[a.soc_source] || a.soc_source;
          let text = ago && ago.min < 2 ? `${name} live` : ago ? `${name} ${ago.text}` : name;
          if (a.soc_estimated) text += ' · est.';
          add({ icon: SOURCE_ICON[a.soc_source] || 'battery', text, cls: ago && ago.min > 720 ? 'stale' : '', entity: this._map.mgr_soc });
          break;
        }
        case 'lock': {
          const l = this._s('lock');
          let locked = null;
          if (this._ok(l)) locked = l.state === 'locked' ? true : l.state === 'unlocked' || l.state === 'open' ? false : null;
          if (locked == null) { const u = this._on('unlocked'); if (u != null) locked = !u; }
          if (locked != null) {
            add({ icon: locked ? 'lock' : 'lockOpenVariant', text: locked ? 'Locked' : 'Unlocked',
              cls: locked ? '' : 'warn', entity: this._map.lock || this._map.unlocked });
          }
          break;
        }
        case 'climate': {
          if (this._on('climate_on') === true) {
            const t = this._num('set_temp');
            add({ icon: 'fan', text: t != null ? `Climate ${this._fmt(t)}°` : 'Climate on', cls: 'active',
              entity: this._map.climate_on });
          }
          if (this._on('defrost') === true) add({ icon: 'carDefrostFront', text: 'Defrost', cls: 'active', entity: this._map.defrost });
          break;
        }
        case 'aux_battery': {
          const v = this._num('aux_battery');
          const volts = this._num('obd_aux_voltage');
          const fault = this._on('aux_fault') === true;
          if (fault) add({ icon: 'carBattery', text: v != null ? `12V ${this._fmt(v)}%` : '12V fault', cls: 'warn', entity: this._map.aux_fault });
          else if (v != null) add({ icon: 'carBattery', text: `12V ${this._fmt(v)}%`,
            cls: v < (cfg.aux_battery_warning ?? 60) ? 'warn' : '', entity: this._map.aux_battery });
          else if (volts != null) add({ icon: 'carBattery', text: `12V ${this._fmt(volts, 1)} V`,
            cls: volts < 12.0 ? 'warn' : '', entity: this._map.obd_aux_voltage });
          break;
        }
        case 'location': {
          const w = this._where();
          if (w) add({ icon: w === 'Home' ? 'home' : 'mapMarker', text: w, entity: this._map.location || this._map.geocode });
          break;
        }
        case 'outside_temp': {
          const t = this._num('outside_temp');
          if (t != null) add({ icon: 'thermometer', text: `${this._fmt(t)}°`, entity: this._map.outside_temp });
          break;
        }
        case 'odometer': {
          const slot = this._num('odometer') != null ? 'odometer' : 'obd_odometer';
          const o = this._num(slot);
          if (o != null) add({ icon: 'counter', text: `${this._fmt(o)} <span class="muted">${esc(this._unit(slot))}</span>`, html: true, entity: this._map[slot] });
          break;
        }
        case 'soh': {
          const slot = this._num('soh') != null ? 'soh' : 'obd_soh';
          const h = this._num(slot);
          if (h != null) add({ icon: 'heartPulse', text: `Health ${this._fmt(h, 1)}%`, entity: this._map[slot] });
          else if (cfg.show_ok && (this._map.soh || this._map.obd_soh)) add({ icon: 'heartPulse', text: 'Health –', cls: 'stale', entity: this._map.soh || this._map.obd_soh });
          break;
        }
        case 'updated': {
          const u = this._s('updated');
          const ago = this._ok(u) ? this._ago(u.state) : null;
          if (ago) add({ icon: ago.min > 720 ? 'clockOutline' : 'refresh', text: ago.text, cls: ago.min > 720 ? 'stale' : '', act: 'refresh' });
          break;
        }
        default: break;
      }
    }
    return chips;
  }

  _renderDebug() {
    if (!this._el.debug) return;
    const slots = [...Object.keys(MGR).map((k) => `mgr_${k}`), ...OBD_SLOTS.map((k) => `obd_${k}`),
      ...CHARGER_SLOTS.map((k) => `charger_${k}`), ...Object.keys(SLOTS)];
    const rows = slots.map((slot) => {
      const id = this._map[slot];
      const st = id ? this._hass.states[id] : null;
      const val = !id ? 'no entity found' : !st ? 'not in hass.states (disabled?)' :
        `${st.state}${st.attributes.unit_of_measurement ? ' ' + st.attributes.unit_of_measurement : ''}`;
      const cls = !id || !st ? 'miss' : BAD.has(String(st.state).toLowerCase()) ? 'unk' : 'ok';
      return `<tr class="${cls}"><td>${slot}</td><td>${esc(val)}</td><td class="eid">${esc(id || '')}</td></tr>`;
    }).join('');
    this._el.debug.innerHTML = `<div class="dbg-head">Device: ${esc(this._mgrDevice || 'not found')} · ${esc(this._attrs().mode || 'no mode')} · Hyundai / Kia car: ${esc(this._kiaDevice || '–')} — red: no entity · grey: unknown/unavailable</div><table>${rows}</table>`;
  }

  _renderChips(ctx) {
    this._renderDebug();
    const chips = this._chipModel(ctx);
    const sig = JSON.stringify(chips);
    if (sig === this._chipSig) return;
    const first = this._chipSig == null;
    this._chipSig = sig;
    this._el.chipsScroll.classList.toggle('empty', chips.length === 0);
    this._el.chips.innerHTML = chips.map((c, i) => `
      <div class="chip ${c.cls || ''}" data-act="${c.act || 'entity'}" data-entity="${esc(c.entity || '')}"
           style="animation-delay:${first ? i * 45 : 0}ms${first ? '' : ';animation:none'}">
        ${icon(c.icon)}<span>${c.html ? c.text : esc(c.text)}</span>
      </div>`).join('');
  }
}

if (!customElements.get('evse-charge-card')) customElements.define('evse-charge-card', EvseChargeCard);
// Earlier names, so dashboards made with HMG Card or Ioniq 5 Card keep working.
for (const old of ['hmg-card', 'ioniq5-card']) {
  if (!customElements.get(old)) customElements.define(old, class extends EvseChargeCard {});
}

window.customCards = window.customCards || [];
if (!window.customCards.some((c) => c.type === 'evse-charge-card')) {
  window.customCards.push({
    type: 'evse-charge-card',
    name: 'EVSE Charge Card',
    description: 'EV range, battery and status, with a charge-target slider if charging control is on.',
    preview: true,
    documentationURL: 'https://github.com/j-inc/ev-charge-manager',
  });
}

console.info(`%c EVSE-CHARGE-CARD %c v${EVSE_CARD_VERSION} `,
  'background:#e8964a;color:#fff;border-radius:4px 0 0 4px;padding:2px 4px',
  'background:#2b2a28;color:#fff;border-radius:0 4px 4px 0;padding:2px 4px');
