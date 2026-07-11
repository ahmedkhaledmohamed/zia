package com.zia.app.data.local;

import androidx.annotation.NonNull;
import androidx.room.DatabaseConfiguration;
import androidx.room.InvalidationTracker;
import androidx.room.RoomDatabase;
import androidx.room.RoomOpenHelper;
import androidx.room.migration.AutoMigrationSpec;
import androidx.room.migration.Migration;
import androidx.room.util.DBUtil;
import androidx.room.util.TableInfo;
import androidx.sqlite.db.SupportSQLiteDatabase;
import androidx.sqlite.db.SupportSQLiteOpenHelper;
import com.zia.app.data.local.dao.ArtifactDao;
import com.zia.app.data.local.dao.ArtifactDao_Impl;
import com.zia.app.data.local.dao.BriefingDao;
import com.zia.app.data.local.dao.BriefingDao_Impl;
import com.zia.app.data.local.dao.GrocerySessionDao;
import com.zia.app.data.local.dao.GrocerySessionDao_Impl;
import com.zia.app.data.local.dao.ProfileDao;
import com.zia.app.data.local.dao.ProfileDao_Impl;
import com.zia.app.data.local.dao.SuggestionDao;
import com.zia.app.data.local.dao.SuggestionDao_Impl;
import java.lang.Class;
import java.lang.Override;
import java.lang.String;
import java.lang.SuppressWarnings;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import javax.annotation.processing.Generated;

@Generated("androidx.room.RoomProcessor")
@SuppressWarnings({"unchecked", "deprecation"})
public final class ZiaDatabase_Impl extends ZiaDatabase {
  private volatile ArtifactDao _artifactDao;

  private volatile BriefingDao _briefingDao;

  private volatile ProfileDao _profileDao;

  private volatile GrocerySessionDao _grocerySessionDao;

  private volatile SuggestionDao _suggestionDao;

  @Override
  @NonNull
  protected SupportSQLiteOpenHelper createOpenHelper(@NonNull final DatabaseConfiguration config) {
    final SupportSQLiteOpenHelper.Callback _openCallback = new RoomOpenHelper(config, new RoomOpenHelper.Delegate(1) {
      @Override
      public void createAllTables(@NonNull final SupportSQLiteDatabase db) {
        db.execSQL("CREATE TABLE IF NOT EXISTS `cached_artifacts` (`id` INTEGER NOT NULL, `userId` INTEGER NOT NULL, `artifactType` TEXT NOT NULL, `title` TEXT NOT NULL, `payloadJson` TEXT NOT NULL, `createdAt` TEXT NOT NULL, `cachedAt` INTEGER NOT NULL, PRIMARY KEY(`id`))");
        db.execSQL("CREATE TABLE IF NOT EXISTS `cached_briefings` (`id` INTEGER NOT NULL, `text` TEXT NOT NULL, `briefingType` TEXT, `hasMealPlan` INTEGER, `hasRoutine` INTEGER, `notificationTitle` TEXT, `notificationBody` TEXT, `cachedAt` INTEGER NOT NULL, PRIMARY KEY(`id`))");
        db.execSQL("CREATE TABLE IF NOT EXISTS `cached_profile` (`userId` INTEGER NOT NULL, `profileJson` TEXT NOT NULL, `cachedAt` INTEGER NOT NULL, PRIMARY KEY(`userId`))");
        db.execSQL("CREATE TABLE IF NOT EXISTS `cached_grocery_sessions` (`id` INTEGER NOT NULL, `status` TEXT NOT NULL, `itemsJson` TEXT, `itemsTotal` INTEGER, `itemsChecked` INTEGER, `cachedAt` INTEGER NOT NULL, PRIMARY KEY(`id`))");
        db.execSQL("CREATE TABLE IF NOT EXISTS `cached_suggestions` (`id` INTEGER NOT NULL, `text` TEXT NOT NULL, `type` TEXT, `icon` TEXT, `cachedAt` INTEGER NOT NULL, PRIMARY KEY(`id`))");
        db.execSQL("CREATE TABLE IF NOT EXISTS room_master_table (id INTEGER PRIMARY KEY,identity_hash TEXT)");
        db.execSQL("INSERT OR REPLACE INTO room_master_table (id,identity_hash) VALUES(42, 'f4616a6151906efd37d7f6f28997af26')");
      }

      @Override
      public void dropAllTables(@NonNull final SupportSQLiteDatabase db) {
        db.execSQL("DROP TABLE IF EXISTS `cached_artifacts`");
        db.execSQL("DROP TABLE IF EXISTS `cached_briefings`");
        db.execSQL("DROP TABLE IF EXISTS `cached_profile`");
        db.execSQL("DROP TABLE IF EXISTS `cached_grocery_sessions`");
        db.execSQL("DROP TABLE IF EXISTS `cached_suggestions`");
        final List<? extends RoomDatabase.Callback> _callbacks = mCallbacks;
        if (_callbacks != null) {
          for (RoomDatabase.Callback _callback : _callbacks) {
            _callback.onDestructiveMigration(db);
          }
        }
      }

      @Override
      public void onCreate(@NonNull final SupportSQLiteDatabase db) {
        final List<? extends RoomDatabase.Callback> _callbacks = mCallbacks;
        if (_callbacks != null) {
          for (RoomDatabase.Callback _callback : _callbacks) {
            _callback.onCreate(db);
          }
        }
      }

      @Override
      public void onOpen(@NonNull final SupportSQLiteDatabase db) {
        mDatabase = db;
        internalInitInvalidationTracker(db);
        final List<? extends RoomDatabase.Callback> _callbacks = mCallbacks;
        if (_callbacks != null) {
          for (RoomDatabase.Callback _callback : _callbacks) {
            _callback.onOpen(db);
          }
        }
      }

      @Override
      public void onPreMigrate(@NonNull final SupportSQLiteDatabase db) {
        DBUtil.dropFtsSyncTriggers(db);
      }

      @Override
      public void onPostMigrate(@NonNull final SupportSQLiteDatabase db) {
      }

      @Override
      @NonNull
      public RoomOpenHelper.ValidationResult onValidateSchema(
          @NonNull final SupportSQLiteDatabase db) {
        final HashMap<String, TableInfo.Column> _columnsCachedArtifacts = new HashMap<String, TableInfo.Column>(7);
        _columnsCachedArtifacts.put("id", new TableInfo.Column("id", "INTEGER", true, 1, null, TableInfo.CREATED_FROM_ENTITY));
        _columnsCachedArtifacts.put("userId", new TableInfo.Column("userId", "INTEGER", true, 0, null, TableInfo.CREATED_FROM_ENTITY));
        _columnsCachedArtifacts.put("artifactType", new TableInfo.Column("artifactType", "TEXT", true, 0, null, TableInfo.CREATED_FROM_ENTITY));
        _columnsCachedArtifacts.put("title", new TableInfo.Column("title", "TEXT", true, 0, null, TableInfo.CREATED_FROM_ENTITY));
        _columnsCachedArtifacts.put("payloadJson", new TableInfo.Column("payloadJson", "TEXT", true, 0, null, TableInfo.CREATED_FROM_ENTITY));
        _columnsCachedArtifacts.put("createdAt", new TableInfo.Column("createdAt", "TEXT", true, 0, null, TableInfo.CREATED_FROM_ENTITY));
        _columnsCachedArtifacts.put("cachedAt", new TableInfo.Column("cachedAt", "INTEGER", true, 0, null, TableInfo.CREATED_FROM_ENTITY));
        final HashSet<TableInfo.ForeignKey> _foreignKeysCachedArtifacts = new HashSet<TableInfo.ForeignKey>(0);
        final HashSet<TableInfo.Index> _indicesCachedArtifacts = new HashSet<TableInfo.Index>(0);
        final TableInfo _infoCachedArtifacts = new TableInfo("cached_artifacts", _columnsCachedArtifacts, _foreignKeysCachedArtifacts, _indicesCachedArtifacts);
        final TableInfo _existingCachedArtifacts = TableInfo.read(db, "cached_artifacts");
        if (!_infoCachedArtifacts.equals(_existingCachedArtifacts)) {
          return new RoomOpenHelper.ValidationResult(false, "cached_artifacts(com.zia.app.data.local.entity.CachedArtifact).\n"
                  + " Expected:\n" + _infoCachedArtifacts + "\n"
                  + " Found:\n" + _existingCachedArtifacts);
        }
        final HashMap<String, TableInfo.Column> _columnsCachedBriefings = new HashMap<String, TableInfo.Column>(8);
        _columnsCachedBriefings.put("id", new TableInfo.Column("id", "INTEGER", true, 1, null, TableInfo.CREATED_FROM_ENTITY));
        _columnsCachedBriefings.put("text", new TableInfo.Column("text", "TEXT", true, 0, null, TableInfo.CREATED_FROM_ENTITY));
        _columnsCachedBriefings.put("briefingType", new TableInfo.Column("briefingType", "TEXT", false, 0, null, TableInfo.CREATED_FROM_ENTITY));
        _columnsCachedBriefings.put("hasMealPlan", new TableInfo.Column("hasMealPlan", "INTEGER", false, 0, null, TableInfo.CREATED_FROM_ENTITY));
        _columnsCachedBriefings.put("hasRoutine", new TableInfo.Column("hasRoutine", "INTEGER", false, 0, null, TableInfo.CREATED_FROM_ENTITY));
        _columnsCachedBriefings.put("notificationTitle", new TableInfo.Column("notificationTitle", "TEXT", false, 0, null, TableInfo.CREATED_FROM_ENTITY));
        _columnsCachedBriefings.put("notificationBody", new TableInfo.Column("notificationBody", "TEXT", false, 0, null, TableInfo.CREATED_FROM_ENTITY));
        _columnsCachedBriefings.put("cachedAt", new TableInfo.Column("cachedAt", "INTEGER", true, 0, null, TableInfo.CREATED_FROM_ENTITY));
        final HashSet<TableInfo.ForeignKey> _foreignKeysCachedBriefings = new HashSet<TableInfo.ForeignKey>(0);
        final HashSet<TableInfo.Index> _indicesCachedBriefings = new HashSet<TableInfo.Index>(0);
        final TableInfo _infoCachedBriefings = new TableInfo("cached_briefings", _columnsCachedBriefings, _foreignKeysCachedBriefings, _indicesCachedBriefings);
        final TableInfo _existingCachedBriefings = TableInfo.read(db, "cached_briefings");
        if (!_infoCachedBriefings.equals(_existingCachedBriefings)) {
          return new RoomOpenHelper.ValidationResult(false, "cached_briefings(com.zia.app.data.local.entity.CachedBriefing).\n"
                  + " Expected:\n" + _infoCachedBriefings + "\n"
                  + " Found:\n" + _existingCachedBriefings);
        }
        final HashMap<String, TableInfo.Column> _columnsCachedProfile = new HashMap<String, TableInfo.Column>(3);
        _columnsCachedProfile.put("userId", new TableInfo.Column("userId", "INTEGER", true, 1, null, TableInfo.CREATED_FROM_ENTITY));
        _columnsCachedProfile.put("profileJson", new TableInfo.Column("profileJson", "TEXT", true, 0, null, TableInfo.CREATED_FROM_ENTITY));
        _columnsCachedProfile.put("cachedAt", new TableInfo.Column("cachedAt", "INTEGER", true, 0, null, TableInfo.CREATED_FROM_ENTITY));
        final HashSet<TableInfo.ForeignKey> _foreignKeysCachedProfile = new HashSet<TableInfo.ForeignKey>(0);
        final HashSet<TableInfo.Index> _indicesCachedProfile = new HashSet<TableInfo.Index>(0);
        final TableInfo _infoCachedProfile = new TableInfo("cached_profile", _columnsCachedProfile, _foreignKeysCachedProfile, _indicesCachedProfile);
        final TableInfo _existingCachedProfile = TableInfo.read(db, "cached_profile");
        if (!_infoCachedProfile.equals(_existingCachedProfile)) {
          return new RoomOpenHelper.ValidationResult(false, "cached_profile(com.zia.app.data.local.entity.CachedProfile).\n"
                  + " Expected:\n" + _infoCachedProfile + "\n"
                  + " Found:\n" + _existingCachedProfile);
        }
        final HashMap<String, TableInfo.Column> _columnsCachedGrocerySessions = new HashMap<String, TableInfo.Column>(6);
        _columnsCachedGrocerySessions.put("id", new TableInfo.Column("id", "INTEGER", true, 1, null, TableInfo.CREATED_FROM_ENTITY));
        _columnsCachedGrocerySessions.put("status", new TableInfo.Column("status", "TEXT", true, 0, null, TableInfo.CREATED_FROM_ENTITY));
        _columnsCachedGrocerySessions.put("itemsJson", new TableInfo.Column("itemsJson", "TEXT", false, 0, null, TableInfo.CREATED_FROM_ENTITY));
        _columnsCachedGrocerySessions.put("itemsTotal", new TableInfo.Column("itemsTotal", "INTEGER", false, 0, null, TableInfo.CREATED_FROM_ENTITY));
        _columnsCachedGrocerySessions.put("itemsChecked", new TableInfo.Column("itemsChecked", "INTEGER", false, 0, null, TableInfo.CREATED_FROM_ENTITY));
        _columnsCachedGrocerySessions.put("cachedAt", new TableInfo.Column("cachedAt", "INTEGER", true, 0, null, TableInfo.CREATED_FROM_ENTITY));
        final HashSet<TableInfo.ForeignKey> _foreignKeysCachedGrocerySessions = new HashSet<TableInfo.ForeignKey>(0);
        final HashSet<TableInfo.Index> _indicesCachedGrocerySessions = new HashSet<TableInfo.Index>(0);
        final TableInfo _infoCachedGrocerySessions = new TableInfo("cached_grocery_sessions", _columnsCachedGrocerySessions, _foreignKeysCachedGrocerySessions, _indicesCachedGrocerySessions);
        final TableInfo _existingCachedGrocerySessions = TableInfo.read(db, "cached_grocery_sessions");
        if (!_infoCachedGrocerySessions.equals(_existingCachedGrocerySessions)) {
          return new RoomOpenHelper.ValidationResult(false, "cached_grocery_sessions(com.zia.app.data.local.entity.CachedGrocerySession).\n"
                  + " Expected:\n" + _infoCachedGrocerySessions + "\n"
                  + " Found:\n" + _existingCachedGrocerySessions);
        }
        final HashMap<String, TableInfo.Column> _columnsCachedSuggestions = new HashMap<String, TableInfo.Column>(5);
        _columnsCachedSuggestions.put("id", new TableInfo.Column("id", "INTEGER", true, 1, null, TableInfo.CREATED_FROM_ENTITY));
        _columnsCachedSuggestions.put("text", new TableInfo.Column("text", "TEXT", true, 0, null, TableInfo.CREATED_FROM_ENTITY));
        _columnsCachedSuggestions.put("type", new TableInfo.Column("type", "TEXT", false, 0, null, TableInfo.CREATED_FROM_ENTITY));
        _columnsCachedSuggestions.put("icon", new TableInfo.Column("icon", "TEXT", false, 0, null, TableInfo.CREATED_FROM_ENTITY));
        _columnsCachedSuggestions.put("cachedAt", new TableInfo.Column("cachedAt", "INTEGER", true, 0, null, TableInfo.CREATED_FROM_ENTITY));
        final HashSet<TableInfo.ForeignKey> _foreignKeysCachedSuggestions = new HashSet<TableInfo.ForeignKey>(0);
        final HashSet<TableInfo.Index> _indicesCachedSuggestions = new HashSet<TableInfo.Index>(0);
        final TableInfo _infoCachedSuggestions = new TableInfo("cached_suggestions", _columnsCachedSuggestions, _foreignKeysCachedSuggestions, _indicesCachedSuggestions);
        final TableInfo _existingCachedSuggestions = TableInfo.read(db, "cached_suggestions");
        if (!_infoCachedSuggestions.equals(_existingCachedSuggestions)) {
          return new RoomOpenHelper.ValidationResult(false, "cached_suggestions(com.zia.app.data.local.entity.CachedSuggestion).\n"
                  + " Expected:\n" + _infoCachedSuggestions + "\n"
                  + " Found:\n" + _existingCachedSuggestions);
        }
        return new RoomOpenHelper.ValidationResult(true, null);
      }
    }, "f4616a6151906efd37d7f6f28997af26", "4d2ebbfb399310002798d2d50bb5979b");
    final SupportSQLiteOpenHelper.Configuration _sqliteConfig = SupportSQLiteOpenHelper.Configuration.builder(config.context).name(config.name).callback(_openCallback).build();
    final SupportSQLiteOpenHelper _helper = config.sqliteOpenHelperFactory.create(_sqliteConfig);
    return _helper;
  }

  @Override
  @NonNull
  protected InvalidationTracker createInvalidationTracker() {
    final HashMap<String, String> _shadowTablesMap = new HashMap<String, String>(0);
    final HashMap<String, Set<String>> _viewTables = new HashMap<String, Set<String>>(0);
    return new InvalidationTracker(this, _shadowTablesMap, _viewTables, "cached_artifacts","cached_briefings","cached_profile","cached_grocery_sessions","cached_suggestions");
  }

  @Override
  public void clearAllTables() {
    super.assertNotMainThread();
    final SupportSQLiteDatabase _db = super.getOpenHelper().getWritableDatabase();
    try {
      super.beginTransaction();
      _db.execSQL("DELETE FROM `cached_artifacts`");
      _db.execSQL("DELETE FROM `cached_briefings`");
      _db.execSQL("DELETE FROM `cached_profile`");
      _db.execSQL("DELETE FROM `cached_grocery_sessions`");
      _db.execSQL("DELETE FROM `cached_suggestions`");
      super.setTransactionSuccessful();
    } finally {
      super.endTransaction();
      _db.query("PRAGMA wal_checkpoint(FULL)").close();
      if (!_db.inTransaction()) {
        _db.execSQL("VACUUM");
      }
    }
  }

  @Override
  @NonNull
  protected Map<Class<?>, List<Class<?>>> getRequiredTypeConverters() {
    final HashMap<Class<?>, List<Class<?>>> _typeConvertersMap = new HashMap<Class<?>, List<Class<?>>>();
    _typeConvertersMap.put(ArtifactDao.class, ArtifactDao_Impl.getRequiredConverters());
    _typeConvertersMap.put(BriefingDao.class, BriefingDao_Impl.getRequiredConverters());
    _typeConvertersMap.put(ProfileDao.class, ProfileDao_Impl.getRequiredConverters());
    _typeConvertersMap.put(GrocerySessionDao.class, GrocerySessionDao_Impl.getRequiredConverters());
    _typeConvertersMap.put(SuggestionDao.class, SuggestionDao_Impl.getRequiredConverters());
    return _typeConvertersMap;
  }

  @Override
  @NonNull
  public Set<Class<? extends AutoMigrationSpec>> getRequiredAutoMigrationSpecs() {
    final HashSet<Class<? extends AutoMigrationSpec>> _autoMigrationSpecsSet = new HashSet<Class<? extends AutoMigrationSpec>>();
    return _autoMigrationSpecsSet;
  }

  @Override
  @NonNull
  public List<Migration> getAutoMigrations(
      @NonNull final Map<Class<? extends AutoMigrationSpec>, AutoMigrationSpec> autoMigrationSpecs) {
    final List<Migration> _autoMigrations = new ArrayList<Migration>();
    return _autoMigrations;
  }

  @Override
  public ArtifactDao artifactDao() {
    if (_artifactDao != null) {
      return _artifactDao;
    } else {
      synchronized(this) {
        if(_artifactDao == null) {
          _artifactDao = new ArtifactDao_Impl(this);
        }
        return _artifactDao;
      }
    }
  }

  @Override
  public BriefingDao briefingDao() {
    if (_briefingDao != null) {
      return _briefingDao;
    } else {
      synchronized(this) {
        if(_briefingDao == null) {
          _briefingDao = new BriefingDao_Impl(this);
        }
        return _briefingDao;
      }
    }
  }

  @Override
  public ProfileDao profileDao() {
    if (_profileDao != null) {
      return _profileDao;
    } else {
      synchronized(this) {
        if(_profileDao == null) {
          _profileDao = new ProfileDao_Impl(this);
        }
        return _profileDao;
      }
    }
  }

  @Override
  public GrocerySessionDao grocerySessionDao() {
    if (_grocerySessionDao != null) {
      return _grocerySessionDao;
    } else {
      synchronized(this) {
        if(_grocerySessionDao == null) {
          _grocerySessionDao = new GrocerySessionDao_Impl(this);
        }
        return _grocerySessionDao;
      }
    }
  }

  @Override
  public SuggestionDao suggestionDao() {
    if (_suggestionDao != null) {
      return _suggestionDao;
    } else {
      synchronized(this) {
        if(_suggestionDao == null) {
          _suggestionDao = new SuggestionDao_Impl(this);
        }
        return _suggestionDao;
      }
    }
  }
}
