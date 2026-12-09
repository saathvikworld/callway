import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../state/app_state.dart';
import '../theme/app_theme.dart';

class SettingsPrivacyScreen extends StatelessWidget {
  const SettingsPrivacyScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AppState>();
    final perms = state.user?.permissions;

    if (perms == null) {
      return const Scaffold(body: Center(child: Text('Not signed in')));
    }

    return Scaffold(
      appBar: AppBar(title: const Text('Settings & Privacy')),
      body: ListView(
        padding: const EdgeInsets.all(14),
        children: [
          SwitchListTile(
            title: const Text('Foreground Location Tracking'),
            value: perms.foregroundLocation,
            onChanged: (v) {
              perms.foregroundLocation = v;
              state.savePermissions(perms);
            },
          ),
          SwitchListTile(
            title: const Text('Background Location Reminders'),
            subtitle: const Text('Needed when phone is locked on your commute'),
            value: perms.backgroundLocation,
            onChanged: (v) {
              perms.backgroundLocation = v;
              state.savePermissions(perms);
            },
          ),
          SwitchListTile(
            title: const Text('Share Task Status With Family'),
            value: perms.shareTaskStatusWithFamily,
            onChanged: (v) {
              perms.shareTaskStatusWithFamily = v;
              state.savePermissions(perms);
            },
          ),
          SwitchListTile(
            title: const Text('Share Live Location With Family'),
            value: perms.shareLiveLocationWithFamily,
            onChanged: (v) {
              perms.shareLiveLocationWithFamily = v;
              state.savePermissions(perms);
            },
          ),
          SwitchListTile(
            title: const Text('AI Voice Calls (TTS)'),
            value: perms.voiceCallsEnabled,
            onChanged: (v) {
              perms.voiceCallsEnabled = v;
              state.savePermissions(perms);
            },
          ),
          SwitchListTile(
            title: const Text('Safe Driving Mode'),
            value: perms.safeDrivingMode,
            onChanged: (v) {
              perms.safeDrivingMode = v;
              state.savePermissions(perms);
            },
          ),
          const SizedBox(height: 16),
          ElevatedButton(
            style: ElevatedButton.styleFrom(backgroundColor: AppTheme.dangerRed),
            onPressed: () async {
              await state.logout();
              if (context.mounted) Navigator.pushNamedAndRemoveUntil(context, '/auth', (_) => false);
            },
            child: const Text('Sign Out'),
          ),
        ],
      ),
    );
  }
}
