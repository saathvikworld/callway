import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../state/app_state.dart';
import '../theme/app_theme.dart';

class HomeDashboardScreen extends StatelessWidget {
  const HomeDashboardScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AppState>();
    final pending = state.tasks.where((t) => t.status == 'pending').toList();
    final familyTasks = state.tasks.where((t) => t.isFamilyShared).toList();
    final completed = state.tasks.where((t) => t.status == 'completed').toList();

    return Scaffold(
      appBar: AppBar(
        title: Text('Hi, ${state.user?.name ?? 'User'}'),
        actions: [
          IconButton(
            icon: const Icon(Icons.history_rounded),
            onPressed: () => Navigator.pushNamed(context, '/history'),
          ),
          IconButton(
            icon: const Icon(Icons.shield_outlined),
            onPressed: () => Navigator.pushNamed(context, '/settings'),
          ),
        ],
      ),
      floatingActionButton: FloatingActionButton.extended(
        backgroundColor: AppTheme.cyanAccent,
        foregroundColor: AppTheme.deepNavy,
        onPressed: () => Navigator.pushNamed(context, '/add-task'),
        icon: const Icon(Icons.add_task),
        label: const Text('Add Task'),
      ),
      body: RefreshIndicator(
        onRefresh: state.refreshAll,
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            Card(
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        Chip(
                          label: Text(state.isTrackingGps ? 'Live GPS Active' : 'GPS Standby'),
                          backgroundColor: AppTheme.elevatedNavy,
                        ),
                        TextButton.icon(
                          onPressed: () => Navigator.pushNamed(context, '/journey'),
                          icon: const Icon(Icons.navigation_rounded),
                          label: const Text('Journey Monitor'),
                        ),
                      ],
                    ),
                    const SizedBox(height: 8),
                    Text(
                      '${pending.length} Pending · ${familyTasks.length} Family · ${completed.length} Completed',
                      style: const TextStyle(fontSize: 16, fontWeight: FontWeight.bold),
                    ),
                    const SizedBox(height: 12),
                    Wrap(
                      spacing: 8,
                      runSpacing: 8,
                      children: [
                        _navChip(context, 'Personal Tasks', '/personal-tasks'),
                        _navChip(context, 'Family Sharing', '/family-tasks'),
                        _navChip(context, 'Shop Map', '/shop-map'),
                        _navChip(context, 'Famous Streets', '/streets'),
                        _navChip(context, 'Shop Timings', '/shop-timings'),
                        _navChip(context, 'Route Alert', '/route-alert'),
                        _navChip(context, 'AI Voice Call', '/ai-call'),
                        _navChip(context, 'Completed', '/completion'),
                      ],
                    ),
                  ],
                ),
              ),
            ),
            const SizedBox(height: 14),
            const Text("Today's Pending Stops", style: TextStyle(fontSize: 15, fontWeight: FontWeight.bold)),
            const SizedBox(height: 8),
            ...pending.map(
              (t) => Card(
                child: ListTile(
                  title: Text(t.title, style: const TextStyle(fontWeight: FontWeight.bold)),
                  subtitle: Text('${t.shopName} · ${t.items.join(', ')}\nAlert ${t.reminderDistanceM}m ahead'),
                  isThreeLine: true,
                  trailing: IconButton(
                    icon: const Icon(Icons.check_circle_outline, color: AppTheme.successGreen),
                    onPressed: () => state.toggleTaskStatus(t.id, 'completed'),
                  ),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _navChip(BuildContext context, String label, String route) {
    return ActionChip(
      label: Text(label),
      onPressed: () => Navigator.pushNamed(context, route),
    );
  }
}
