import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../state/app_state.dart';

class ReminderHistoryScreen extends StatelessWidget {
  const ReminderHistoryScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final reminders = context.watch<AppState>().reminders;

    return Scaffold(
      appBar: AppBar(title: const Text('Reminder History')),
      body: ListView.builder(
        padding: const EdgeInsets.all(14),
        itemCount: reminders.length,
        itemBuilder: (_, i) {
          final r = reminders[i];
          return Card(
            child: ListTile(
              title: Text('${r['task_title']} · ${r['shop_name']}'),
              subtitle: Text('${r['reminder_type']} · ${r['acknowledgement_status']}\n${r['message']}'),
              isThreeLine: true,
            ),
          );
        },
      ),
    );
  }
}
