# MOMENTUM M2 AEBT · Firmware 1.0.14

172 Nautilus command pairs with 180 variants in total. All IDs are hexadecimal. Further fields after group and command are subcommands.
The branch targets come from vm.app. The names come from [secomparser.dll](../nautilus/commands_secomparser.txt). The effect on the M2 may differ.
The addresses are XAP word addresses in vm.asm (not included). Multiply by two for Ghidra. The dispatcher starts at 01dba3 (Ghidra 03b746).
"Code" only means that the routine contains more than an immediate constant return. It can still pass on a rejection. Constant 0x5 is probably a rejection. [Tests on the device](../nautilus/NOTES.md) are documented separately.
**Be careful** with 01/06 (DFU mode) and with reboot, pairing and memory commands. No commands were sent to create this list.

## Group 01

| ID | Name from DLL | Call | Routine | Return / code |
|---|---|---|---|---|
| 01/01 | Service_Ping | 01dfdb | 01e8c0 | Constant 0x0 |
| 01/02 | Service_GetProductId | 01dfe1 | 01e8c2 | Code |
| 01/03 | Service_GetSwVersion | 01dfea | 01e916 | Code |
| 01/04 | Service_GetProtocolVersion | 01dff3 | 01e92a | Code |
| 01/05 | Service_GetSerial | 01dffc | 01e934 | Code |
| 01/06 | Service_EnterDfu | 01e005 | 01e957 | Code |
| 01/07 | Service_GetReleaseInfo | 01e00e | 01e8f9 | Code |
| 01/08 | Service_GetNumberOfSubDevices | 01e017 | 01e963 | Code |
| 01/09 | Service_GetSubDevicesConnected | 01e020 | 01e968 | Code |

## Group 02

| ID | Name from DLL | Call | Routine | Return / code |
|---|---|---|---|---|
| 02/01 | Prod_GetTestMode | 01e172 | 01e6ac | Code |
| 02/02 | Prod_SetTestMode | 01e17b | 01e6b4 | Code |
| 02/03 | Prod_WarmReboot | 01e181 | 01e6bb | Code |
| 02/04 | Prod_ControlLed | 01e187 | 01e6c0 | Code |
| 02/05 | Prod_EnablePairing | 01e18d | 01e6e2 | Code |
| 02/06 | Prod_Connect | 01e193 | 01e70a | Code |
| 02/07 | Prod_Disconnect | 01e199 | 01e70f | Code |
| 02/08 | Prod_IsPaired | 01e19f | 01e714 | Code |
| 02/09 | Prod_IsInPairingMode | 01e1a8 | 01e731 | Code |
| 02/10 | Prod_IsConnected | 01e1b1 | 01e73a | Code |
| 02/11 | Prod_IsDisconnected | 01e1ba | 01e743 | Code |
| 02/12 | Prod_IsAudioOpen | 01e1c3 | 01e74c | Code |
| 02/13 | Prod_IsAudioClosed | 01e1cc | 01e755 | Constant 0x5 |
| 02/14 | Prod_GetConnectedDeviceBdAddr | 01e1d5 | 01e757 | Code |
| 02/15 | Prod_GetNbrLinkKeys | 01e1de | 01e779 | Code |
| 02/16 | Prod_GetLinkKey | 01e1e7 | 01e7c5 | Code |
| 02/17 | Prod_ClearLinkKeys | 01e1ef | 01e7f9 | Code |
| 02/18 | Prod_GetBdAddr | 01e1f4 | 01e800 | Code |
| 02/19 | Prod_ReadCalibrationData | 01e1fc | 01e823 | Code |
| 02/20 | Prod_StoreCalibrationData | 01e204 | 01e830 | Code |
| 02/21 | Prod_GetTestManagerState | 01e209 | 01e83d | Constant 0x5 |
| 02/22 | Prod_StartMicTest | 01e211 | 01e83f | Constant 0x5 |
| 02/23 | Prod_GetMicTestResult | 01e216 | 01e841 | Constant 0x5 |
| 02/24 | Prod_IsMeasurementComplete | 01e21e | 01e843 | Constant 0x5 |
| 02/25 | Prod_KalimbaWarmReset | 01e226 | 01e845 | Code |
| 02/26 | Prod_KalimbaLoadImage | 01e22e | 01e84e | Code |
| 02/27 | Prod_VolControl | 01e236 | 01e859 | Code |
| 02/28 | Prod_SetLinkKey | 01e23b | 01e861 | Constant 0x5 |
| 02/29 | Prod_ConfigureDspFeatureList | 01e240 | 01e86c | Code |
| 02/30 | Prod_OpenAudio | 01e245 | 01e873 | Code |
| 02/31 | Prod_CloseAudio | 01e24a | 01e890 | Code |
| 02/32 | Prod_ConfigureSideTone | 01e24f | 01e863 | Code |
| 02/33/01 | Prod_Dhsg_Read | 01e25e | 01e8aa | Code |
| 02/33/02 | Prod_Dhsg_Write | 01e266 | 01e8b0 | Code |

## Group 03

| ID | Name from DLL | Call | Routine | Return / code |
|---|---|---|---|---|
| 03/00/01 | Dev_Dsp_GetDm | 01e11e | 016e78 | Code |
| 03/00/02 | Dev_Dsp_SetDm | 01e127 | 016e9f | Code |
| 03/01/00/00 | Dev_Vm_Sem_GetMaxNumDelayedEvents | 01e15e | 016e2b | Constant 0x5 |
| 03/01/01 | Dev_Vm_GetDm | 01e138 | 016e37 | Code |
| 03/01/02 | Dev_Vm_GetDmBlock | 01e141 | 016e44 | Code |
| 03/01/03 | Dev_Vm_SetDm | 01e14a | 016e50 | Code |
| 03/01/04 | Dev_Vm_SetDmBlock | 01e150 | 016e5f | Code |
| 03/02 | Dev_GetPanicList | 01e07a | 016e07 | Code |
| 03/03 | Dev_ClearPanicList | 01e083 | 016e19 | Code |
| 03/04 | Dev_GetTemperature | 01e089 | 016ea3 | Code |
| 03/05 | Dev_GetLinkQuality | 01e092 | 016edf | Code |
| 03/06 | Dev_GetRssi | 01e09b | 016f20 | Code |
| 03/07 | Dev_UpdateGain | 01e0a4 | 016f61 | Code |
| 03/08 | Dev_ReadCurrentGain | 01e0aa | 016f68 | Code |
| 03/09 | Dev_ReadSampleRate | 01e0b3 | 016f9c | Code |
| 03/10 | Dev_EnableAudioLoopBack | 01e0bc | 016fa5 | Code |
| 03/11 | Dev_GetBatteryVoltageLevel | 01e0c2 | 016fb1 | Code |
| 03/12 | Dev_GetChargingStatus | 01e0cb | 016fbf | Code |
| 03/13 | Dev_ConfigureIIRCodecFilter | 01e0d4 | 016f75 | Code |
| 03/14 | Dev_SetIIRCodecFilter | 01e0da | 016f8b | Code |
| 03/15 | Dev_GetIIRCodecFilterConfig | 01e0e3 | 016f7f | Code |
| 03/16 | Dev_GetCurrentSetIIRCodecFilter | 01e0ec | 016f93 | Code |
| 03/17 | Dev_ConfigureDspDebugFeatureList | 01e0f5 | 016fc5 | Code |
| 03/18 | Dev_GetPSKey | 01e0fb | 016fcb | Code |
| 03/19 | Dev_SetPSKey | 01e104 | 016fe3 | Code |
| 03/1A | Dev_GetRXPacketStatistic | 01e10a | 016fef | Code |

## Group 04

| ID | Name from DLL | Call | Routine | Return / code |
|---|---|---|---|---|
| 04/01 | Application_AvailableCodecs | 01e039 | 01e2da | Code |
| 04/04 | Application_GetAudioDetect | 01e042 | 01e2f3 | Code |
| 04/05 | Application_SetAudioDetect | 01e04b | 01e302 | Code |
| 04/06 | Application_ControlPtsMode | 01e051 | 01e2f1 | Constant 0x5 |
| 04/07 | Application_ControlAudioTransfer | 01e057 | 01e310 | Constant 0x5 |
| 04/08 | Application_TransferAudio | 01e05d | 01e312 | Constant 0x5 |
| 04/09 | Application_ControlA2dpPtsMode | 01e063 | 01e314 | Constant 0x5 |
| 04/10 | Application_CodecSelection | 01e069 | 01e2e9 | Code |

## Group 05

| ID | Name from DLL | Call | Routine | Return / code |
|---|---|---|---|---|
| 05/01 | Call_MemDial | 01df0f | 01e353 | Constant 0x5 |
| 05/02 | Call_DefaultCallerId | 01dfa8 | 01e33f | Constant 0x5 |
| 05/03 | Call_Redial | 01df15 | 01e355 | Constant 0x5 |
| 05/04 | Call_SetSignalStrength | 01df1b | 01e357 | Constant 0x5 |
| 05/05 | Call_Roaming | 01df21 | 01e359 | Constant 0x5 |
| 05/06 | Call_SetBattLevel | 01df27 | 01e35b | Constant 0x5 |
| 05/07 | Call_SetPacketType | 01df2d | 01e35d | Constant 0x5 |
| 05/08 | Call_SetWideBandSpeechNegotiation | 01df33 | 01e35f | Constant 0x5 |
| 05/09 | Call_SendAtCommand | 01df39 | 01e368 | Code |
| 05/0A | Call_SetAtCmdSniff | 01df42 | 01e375 | Constant 0x5 |
| 05/0B | Call_TransferAudio | 01df48 | 01e361 | Code |
| 05/0C | Call_SetPhoneNumber | 01df4e | 01e377 | Constant 0x5 |
| 05/0D | Call_OpenAudioInAg | 01df57 | 01e364 | Constant 0x5 |
| 05/0E | Call_AvailableCodecs | 01df5d | 01e34d | Code |
| 05/0F | Call_CodecSelection | 01df66 | 01e350 | Code |
| 05/10 | Call_OpenAudio | 01df6c | 01e345 | Code |
| 05/11 | Call_CloseAudio | 01df72 | 01e349 | Code |
| 05/12 | Call_GetAudioState | 01df78 | 01e341 | Code |
| 05/13 | Call_SetCallIndicatorMode | 01df81 | 01e366 | Constant 0x5 |
| 05/14 | Call_AutoAnswer | 01df87 | 01e379 | Code |
| 05/15 | Call_AutomaticAudioTransfer | 01df8d | 01e381 | Constant 0x5 |
| 05/16 | Call_SetServiceAvailability | 01df93 | 01e383 | Constant 0x5 |
| 05/17 | Call_SetStereoConferenceMode | 01df99 | 01e387 | Constant 0x5 |
| 05/18 | Call_GetStereoConferenceMode | 01df9f | 01e385 | Constant 0x5 |

## Group 06

| ID | Name from DLL | Call | Routine | Return / code |
|---|---|---|---|---|
| 06/01 | Device_AddAuthDevice | 01de58 | 01e40d | Code |
| 06/02 | Device_GetAuthDevice | 01de61 | 01e448 | Code |
| 06/03 | Device_AddAuthDeviceAttributes | 01de6a | 01e519 | Code |
| 06/04 | Device_GetAuthDeviceAttributes | 01de73 | 01e584 | Code |
| 06/05 | Device_ActiveConnect | 01de7c | 01e5e7 | Code |
| 06/06 | Device_OverrideLinkPolicy | 01de82 | 01e5ef | Constant 0x5 |
| 06/07 | Device_ResetLinkPolicy | 01de8b | 01e5f1 | Constant 0x5 |
| 06/08 | Device_SetDiscoverableMode | 01de94 | 01e3b9 | Code |
| 06/09 | Device_EnablePairing | 01de9a | 01e389 | Code |
| 06/0A | Device_Connect | 01dea0 | 01e38d | Code |
| 06/0B | Device_Disconnect | 01dea6 | 01e391 | Code |
| 06/0C | Device_IsPaired | 01deac | 01e395 | Code |
| 06/0D | Device_IsInPairingMode | 01deb5 | 01e399 | Code |
| 06/0E | Device_IsConnected | 01debe | 01e39d | Code |
| 06/0F | Device_IsDisconnected | 01dec7 | 01e3a1 | Code |
| 06/10 | Device_GetConnectedDeviceBdAddr | 01ded0 | 01e3a5 | Code |
| 06/11 | Device_GetNbrLinkKeys | 01ded9 | 01e3a9 | Code |
| 06/12 | Device_GetLinkKey | 01dee2 | 01e3ad | Code |
| 06/13 | Device_ClearLinkKeys | 01deeb | 01e3b1 | Code |
| 06/14 | Device_GetBdAddr | 01def1 | 01e3b5 | Code |
| 06/15 | Device_GetAuthDeviceIdentifier | 01defa | 01e4ab | Code |

## Group 07

| ID | Name from DLL | Call | Routine | Return / code |
|---|---|---|---|---|
| 07/01 | Tone_SetAudioPromptsMode | 01de47 | 01e9c1 | Code |

## Group 08

| ID | Name from DLL | Call | Routine | Return / code |
|---|---|---|---|---|
| 08/01 | Input_GetPioState | 01de1e | 01e649 | Code |
| 08/02 | Input_SimulateEvent | 01de27 | 01e69a | Code |
| 08/03 | Input_GetPseudoState | 01de2d | 01e698 | Constant 0x5 |
| 08/04 | Input_GetADC | 01de36 | 01e653 | Code |

## Group 09

| ID | Name from DLL | Call | Routine | Return / code |
|---|---|---|---|---|
| 09/01 | USB_GetProductString | 01ddd9 | 01e9c9 | Code |
| 09/EF/01 | USB_HID_Configure | 01ddf3 | 01e9dd | Code |
| 09/EF/02 | USB_HID_GetType | 01ddfc | 01e9ed | Code |
| 09/EF/03 | USB_HID_SetType | 01de05 | 01e9f6 | Code |

## Group 0A

| ID | Name from DLL | Call | Routine | Return / code |
|---|---|---|---|---|
| 0A/01 | Sound_GetAudioDetect | 01dda0 | 01e96d | Code |
| 0A/02 | Sound_SetAudioDetect | 01dda9 | 01e971 | Code |
| 0A/03 | Sound_SetExternalisation | 01ddaf | 01e977 | Constant 0x5 |
| 0A/04 | Sound_GetExternalisation | 01ddb5 | 01e975 | Constant 0x5 |
| 0A/05 | Sound_SetSecureConference | 01ddbe | 01e97b | Constant 0x5 |
| 0A/06 | Sound_GetSecureConference | 01ddc4 | 01e979 | Constant 0x5 |

## Group 0B

| ID | Name from DLL | Call | Routine | Return / code |
|---|---|---|---|---|
| 0B/01 | Exception_GetPanicList | 01dd86 | 01e618 | Code |
| 0B/02 | Exception_ClearPanicList | 01dd8f | 01e61c | Code |

## Group 0C

| ID | Name from DLL | Call | Routine | Return / code |
|---|---|---|---|---|
| 0C/01 | Dsp_GetDm | 01dd4e | 01e601 | Code |
| 0C/02 | Dsp_SetDm | 01dd57 | 01e607 | Code |
| 0C/03 | Dsp_ConfigureDspDebugFeatureList | 01dd5d | 01e5fd | Code |
| 0C/04 | Dsp_ConfigureDspFeatureList | 01dd63 | 01e614 | Code |
| 0C/05 | Dsp_KalimbaReset | 01dd69 | 01e60c | Code |
| 0C/06 | Dsp_KalimbaLoadImage | 01dd72 | 01e610 | Code |

## Group 0D

| ID | Name from DLL | Call | Routine | Return / code |
|---|---|---|---|---|
| 0D/01 | Vm_GetDm | 01dd25 | 01ea02 | Code |
| 0D/02 | Vm_GetDmBlock | 01dd2e | 01ea07 | Code |
| 0D/03 | Vm_SetDm | 01dd37 | 01ea0c | Code |
| 0D/04 | Vm_SetDmBlock | 01dd3d | 01ea11 | Code |

## Group 0E

| ID | Name from DLL | Call | Routine | Return / code |
|---|---|---|---|---|
| 0E/01 | HW_GetTemperature | 01dd09 | 01e628 | Code |

## Group 0F

| ID | Name from DLL | Call | Routine | Return / code |
|---|---|---|---|---|
| 0F/01 | RF_GetLinkQuality | 01dce6 | 01e8b8 | Code |
| 0F/02 | RF_GetRssi | 01dcef | 01e8bc | Code |
| 0F/03 | RF_GetRXPacketStatistic | 01dcf8 | 01e8b4 | Code |

## Group 10

| ID | Name from DLL | Call | Routine | Return / code |
|---|---|---|---|---|
| 10/01 | SpeakerMic_UpdateGain | 01dc6c | 01e985 | Code |
| 10/02 | SpeakerMic_ReadCurrentGain | 01dc72 | 01e99b | Code |
| 10/03 | SpeakerMic_ReadSampleRate | 01dc7b | 01e99f | Code |
| 10/04 | SpeakerMic_EnableAudioLoopBack | 01dc84 | 01e9a3 | Code |
| 10/05 | SpeakerMic_ReadCalibrationData | 01dc8a | 01e97d | Code |
| 10/06 | SpeakerMic_StoreCalibrationData | 01dc93 | 01e981 | Code |
| 10/07 | SpeakerMic_VolControl | 01dc99 | 01e9b7 | Code |
| 10/08 | SpeakerMic_ConfigureIIRCodecFilter | 01dc9f | 01e9a7 | Code |
| 10/09 | SpeakerMic_SetIIRCodecFilter | 01dca5 | 01e9af | Code |
| 10/0A | SpeakerMic_GetIIRCodecFilterConfig | 01dcae | 01e9ab | Code |
| 10/0B | SpeakerMic_GetCurrentSetIIRCodecFilter | 01dcb7 | 01e9b3 | Code |
| 10/0C | SpeakerMic_ConfigureSideTone | 01dcc0 | 01e9bb | Code |
| 10/0D | SpeakerMic_SetCurrentGain | 01dcc6 | 01e989 | Code |
| 10/0E | SpeakerMic_SetLimiter | 01dccc | 01e9bf | Constant 0x5 |

## Group 11

| ID | Name from DLL | Call | Routine | Return / code |
|---|---|---|---|---|
| 11/01 | Flash_GetPSKey | 01dc52 | 01e620 | Code |
| 11/02 | Flash_SetPSKey | 01dc5b | 01e624 | Code |

## Group 12

| ID | Name from DLL | Call | Routine | Return / code |
|---|---|---|---|---|
| 12/01 | Battery_GetBatteryVoltageLevel | 01dc35 | 01e316 | Code |
| 12/02 | Battery_GetChargingStatus | 01dc3e | 01e31a | Code |

## Group 13

| ID | Name from DLL | Call | Routine | Return / code |
|---|---|---|---|---|
| 13/01 | Boot_GetBootMode | 01dc15 | 01e333 | Code |
| 13/02 | Boot_SetBootMode | 01dc1e | 01e337 | Code |
| 13/03 | Boot_WarmReboot | 01dc24 | 01e33b | Code |

## Group 14

| ID | Name from DLL | Call | Routine | Return / code |
|---|---|---|---|---|
| 14/01 | Output_ControlLed | 01dbfe | 01e6a9 | Code |

## Group 15

| ID | Name from DLL | Call | Routine | Return / code |
|---|---|---|---|---|
| 15/01 | Dhsg_Read | 01dbe7 | 01e5f3 | Code |
| 15/02 | Dhsg_Write | 01dbf0 | 01e5f8 | Code |

## Group 16

| ID | Name from DLL | Call | Routine | Return / code |
|---|---|---|---|---|
| 16/01 | BLE_SetMode | 01dbd6 | 01e31e | Code |

## Group 17

| ID | Name from DLL | Call | Routine | Return / code |
|---|---|---|---|---|
| 17/01 | ANC_GetData | 01dbbf | 01e2c5 | Code |
| 17/02 | ANC_SetData | 01dbc8 | 01e2d0 | Code |

## Bluetooth AT strings

These text templates are in the data section. They may be outgoing messages. The offsets refer to the original file vm.app.

| Byte offset | Template |
|---|---|
| 0x42938 | `AT+XAPL=%04x-%04x-%04d,%d` |
| 0x42a1c | `AT+IPHONEACCEV=1,%d,%d` |
| 0x47814 | `ATA` |
| 0x4781e | `AT+CHUP` |
| 0x47b84 | `AT+BRSF=%d` |
| 0x47b9c | `AT+BAC=` |
| 0x47bb8 | `AT+CIND=?` |
| 0x47bce | `AT+CIND?` |
| 0x47be2 | `AT+CMER=3, 0, 0, 1` |
| 0x47c0a | `AT+CHLD=?` |
| 0x47c20 | `AT+VGS=00` |
| 0x47c36 | `AT+VGM=00` |
| 0x47c4c | `AT+BCC` |
| 0x47c5c | `AT+BCS=%d` |
| 0x47c72 | `AT+CLIP=1` |
| 0x47c88 | `AT+CLIP=0` |
| 0x47c9e | `AT+CSRSF=%d,%d,%d,%d,%d,%d,%d` |
| 0x47cec | `AT+CSRBATT=%d` |
| 0x47d0a | `AT+CSRPWR=%d` |
| 0x47d26 | `AT+CSRGETSMS=%d` |
| 0x47d48 | `AT+CLCC` |
| 0x47d5a | `ATD>;` |
| 0x47d66 | `AT+BLDN` |
| 0x47d78 | `AT+VTS=%c` |
| 0x47d8e | `AT+CMEE=1` |
| 0x47da4 | `AT+CKPD=200` |
| 0x47e3e | `AT+BIA=0,0` |
| 0x47e60 | `AT+CHLD=%d%d` |
| 0x47e7c | `AT+CHLD=%d` |
| 0x47e94 | `AT+CCWA=%d` |
| 0x47eac | `AT+COPS=3,0` |
| 0x47ec6 | `AT+COPS?` |
| 0x47eda | `AT+NREC=0` |
| 0x47f8e | `AT+BTRH?` |
| 0x47fa2 | `AT+BTRH=%d` |
| 0x47fd2 | `AT+CNUM` |
| 0x47fe4 | `AT+BVRA=1` |
| 0x47ffa | `AT+BVRA=0` |
| 0x48010 | `AT+BINP=1` |
