package com.zia.app.data.local.dao;

import android.database.Cursor;
import android.os.CancellationSignal;
import androidx.annotation.NonNull;
import androidx.annotation.Nullable;
import androidx.room.CoroutinesRoom;
import androidx.room.EntityInsertionAdapter;
import androidx.room.RoomDatabase;
import androidx.room.RoomSQLiteQuery;
import androidx.room.SharedSQLiteStatement;
import androidx.room.util.CursorUtil;
import androidx.room.util.DBUtil;
import androidx.sqlite.db.SupportSQLiteStatement;
import com.zia.app.data.local.entity.CachedBriefing;
import java.lang.Boolean;
import java.lang.Class;
import java.lang.Exception;
import java.lang.Integer;
import java.lang.Object;
import java.lang.Override;
import java.lang.String;
import java.lang.SuppressWarnings;
import java.util.Collections;
import java.util.List;
import java.util.concurrent.Callable;
import javax.annotation.processing.Generated;
import kotlin.Unit;
import kotlin.coroutines.Continuation;

@Generated("androidx.room.RoomProcessor")
@SuppressWarnings({"unchecked", "deprecation"})
public final class BriefingDao_Impl implements BriefingDao {
  private final RoomDatabase __db;

  private final EntityInsertionAdapter<CachedBriefing> __insertionAdapterOfCachedBriefing;

  private final SharedSQLiteStatement __preparedStmtOfDeleteAll;

  public BriefingDao_Impl(@NonNull final RoomDatabase __db) {
    this.__db = __db;
    this.__insertionAdapterOfCachedBriefing = new EntityInsertionAdapter<CachedBriefing>(__db) {
      @Override
      @NonNull
      protected String createQuery() {
        return "INSERT OR REPLACE INTO `cached_briefings` (`id`,`text`,`briefingType`,`hasMealPlan`,`hasRoutine`,`notificationTitle`,`notificationBody`,`cachedAt`) VALUES (?,?,?,?,?,?,?,?)";
      }

      @Override
      protected void bind(@NonNull final SupportSQLiteStatement statement,
          @NonNull final CachedBriefing entity) {
        statement.bindLong(1, entity.getId());
        statement.bindString(2, entity.getText());
        if (entity.getBriefingType() == null) {
          statement.bindNull(3);
        } else {
          statement.bindString(3, entity.getBriefingType());
        }
        final Integer _tmp = entity.getHasMealPlan() == null ? null : (entity.getHasMealPlan() ? 1 : 0);
        if (_tmp == null) {
          statement.bindNull(4);
        } else {
          statement.bindLong(4, _tmp);
        }
        final Integer _tmp_1 = entity.getHasRoutine() == null ? null : (entity.getHasRoutine() ? 1 : 0);
        if (_tmp_1 == null) {
          statement.bindNull(5);
        } else {
          statement.bindLong(5, _tmp_1);
        }
        if (entity.getNotificationTitle() == null) {
          statement.bindNull(6);
        } else {
          statement.bindString(6, entity.getNotificationTitle());
        }
        if (entity.getNotificationBody() == null) {
          statement.bindNull(7);
        } else {
          statement.bindString(7, entity.getNotificationBody());
        }
        statement.bindLong(8, entity.getCachedAt());
      }
    };
    this.__preparedStmtOfDeleteAll = new SharedSQLiteStatement(__db) {
      @Override
      @NonNull
      public String createQuery() {
        final String _query = "DELETE FROM cached_briefings";
        return _query;
      }
    };
  }

  @Override
  public Object insert(final CachedBriefing briefing,
      final Continuation<? super Unit> $completion) {
    return CoroutinesRoom.execute(__db, true, new Callable<Unit>() {
      @Override
      @NonNull
      public Unit call() throws Exception {
        __db.beginTransaction();
        try {
          __insertionAdapterOfCachedBriefing.insert(briefing);
          __db.setTransactionSuccessful();
          return Unit.INSTANCE;
        } finally {
          __db.endTransaction();
        }
      }
    }, $completion);
  }

  @Override
  public Object deleteAll(final Continuation<? super Unit> $completion) {
    return CoroutinesRoom.execute(__db, true, new Callable<Unit>() {
      @Override
      @NonNull
      public Unit call() throws Exception {
        final SupportSQLiteStatement _stmt = __preparedStmtOfDeleteAll.acquire();
        try {
          __db.beginTransaction();
          try {
            _stmt.executeUpdateDelete();
            __db.setTransactionSuccessful();
            return Unit.INSTANCE;
          } finally {
            __db.endTransaction();
          }
        } finally {
          __preparedStmtOfDeleteAll.release(_stmt);
        }
      }
    }, $completion);
  }

  @Override
  public Object get(final Continuation<? super CachedBriefing> $completion) {
    final String _sql = "SELECT * FROM cached_briefings WHERE id = 1";
    final RoomSQLiteQuery _statement = RoomSQLiteQuery.acquire(_sql, 0);
    final CancellationSignal _cancellationSignal = DBUtil.createCancellationSignal();
    return CoroutinesRoom.execute(__db, false, _cancellationSignal, new Callable<CachedBriefing>() {
      @Override
      @Nullable
      public CachedBriefing call() throws Exception {
        final Cursor _cursor = DBUtil.query(__db, _statement, false, null);
        try {
          final int _cursorIndexOfId = CursorUtil.getColumnIndexOrThrow(_cursor, "id");
          final int _cursorIndexOfText = CursorUtil.getColumnIndexOrThrow(_cursor, "text");
          final int _cursorIndexOfBriefingType = CursorUtil.getColumnIndexOrThrow(_cursor, "briefingType");
          final int _cursorIndexOfHasMealPlan = CursorUtil.getColumnIndexOrThrow(_cursor, "hasMealPlan");
          final int _cursorIndexOfHasRoutine = CursorUtil.getColumnIndexOrThrow(_cursor, "hasRoutine");
          final int _cursorIndexOfNotificationTitle = CursorUtil.getColumnIndexOrThrow(_cursor, "notificationTitle");
          final int _cursorIndexOfNotificationBody = CursorUtil.getColumnIndexOrThrow(_cursor, "notificationBody");
          final int _cursorIndexOfCachedAt = CursorUtil.getColumnIndexOrThrow(_cursor, "cachedAt");
          final CachedBriefing _result;
          if (_cursor.moveToFirst()) {
            final int _tmpId;
            _tmpId = _cursor.getInt(_cursorIndexOfId);
            final String _tmpText;
            _tmpText = _cursor.getString(_cursorIndexOfText);
            final String _tmpBriefingType;
            if (_cursor.isNull(_cursorIndexOfBriefingType)) {
              _tmpBriefingType = null;
            } else {
              _tmpBriefingType = _cursor.getString(_cursorIndexOfBriefingType);
            }
            final Boolean _tmpHasMealPlan;
            final Integer _tmp;
            if (_cursor.isNull(_cursorIndexOfHasMealPlan)) {
              _tmp = null;
            } else {
              _tmp = _cursor.getInt(_cursorIndexOfHasMealPlan);
            }
            _tmpHasMealPlan = _tmp == null ? null : _tmp != 0;
            final Boolean _tmpHasRoutine;
            final Integer _tmp_1;
            if (_cursor.isNull(_cursorIndexOfHasRoutine)) {
              _tmp_1 = null;
            } else {
              _tmp_1 = _cursor.getInt(_cursorIndexOfHasRoutine);
            }
            _tmpHasRoutine = _tmp_1 == null ? null : _tmp_1 != 0;
            final String _tmpNotificationTitle;
            if (_cursor.isNull(_cursorIndexOfNotificationTitle)) {
              _tmpNotificationTitle = null;
            } else {
              _tmpNotificationTitle = _cursor.getString(_cursorIndexOfNotificationTitle);
            }
            final String _tmpNotificationBody;
            if (_cursor.isNull(_cursorIndexOfNotificationBody)) {
              _tmpNotificationBody = null;
            } else {
              _tmpNotificationBody = _cursor.getString(_cursorIndexOfNotificationBody);
            }
            final long _tmpCachedAt;
            _tmpCachedAt = _cursor.getLong(_cursorIndexOfCachedAt);
            _result = new CachedBriefing(_tmpId,_tmpText,_tmpBriefingType,_tmpHasMealPlan,_tmpHasRoutine,_tmpNotificationTitle,_tmpNotificationBody,_tmpCachedAt);
          } else {
            _result = null;
          }
          return _result;
        } finally {
          _cursor.close();
          _statement.release();
        }
      }
    }, $completion);
  }

  @NonNull
  public static List<Class<?>> getRequiredConverters() {
    return Collections.emptyList();
  }
}
